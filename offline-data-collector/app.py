#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
项目数据采集软件V1.0.0.0 - Backend Server
跨平台适配: ARM64+Linux / amd64+Linux / amd64+Windows
BS架构: Flask 提供 REST API + 静态页面服务

离线设计: 优先从项目自带的 libs/ 目录加载依赖，无需联网安装。
"""

import os
import sys

# ---------- 离线依赖: 优先使用捆绑的 libs/ 目录 ----------
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_LIBS_DIR = os.path.join(_BASE_DIR, "libs")
if os.path.isdir(_LIBS_DIR):
    # 插入到 sys.path 最前面，确保优先于系统 site-packages
    sys.path.insert(0, _LIBS_DIR)

import json
import uuid
import shutil
import zipfile
import tempfile
import traceback
from datetime import datetime
from pathlib import Path

from flask import (
    Flask, request, jsonify, send_file, render_template,
    send_from_directory
)
from flask_cors import CORS
import openpyxl
import xlrd

# ---------------------------------------------------------------------------
# App & paths
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
UPLOADS_DIR = BASE_DIR / "uploads"
ATTACHMENTS_DIR = BASE_DIR / "attachments"
EXPORTS_DIR = BASE_DIR / "exports"

for d in (UPLOADS_DIR, ATTACHMENTS_DIR, EXPORTS_DIR):
    d.mkdir(parents=True, exist_ok=True)

app = Flask(__name__, static_folder="static", template_folder="templates")
CORS(app)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024 * 1024  # 1 GB

# ---------------------------------------------------------------------------
# In-memory state (per-session, per-sheet)
# ---------------------------------------------------------------------------

# 工作簿级数据: 每个 sheet 拥有独立的 template / data / attachment_files
current_workbook = {
    "sheet_names": [],        # ["Sheet1", "Sheet2", ...]
    "sheets": {},             # sheet_name -> { "template": {...}, "data": {}, "attachment_files": {} }
}
current_sheet_name = None     # 当前激活的 sheet 名称

# 向后兼容别名 - 由辅助函数动态获取
def _current_sheet_state():
    """获取当前 sheet 的状态字典"""
    if current_sheet_name and current_sheet_name in current_workbook.get("sheets", {}):
        return current_workbook["sheets"][current_sheet_name]
    return None

def _get_current_template():
    state = _current_sheet_state()
    return state["template"] if state else None

def _get_current_data():
    state = _current_sheet_state()
    return state["data"] if state else {}

def _get_current_attachment_files():
    state = _current_sheet_state()
    return state["attachment_files"] if state else {}

SIMPLE_SESSION = {"id": str(uuid.uuid4())[:8]}


def reset_state():
    """重置所有工作簿状态"""
    global current_workbook, current_sheet_name
    current_workbook = {"sheet_names": [], "sheets": {}}
    current_sheet_name = None


# ---------------------------------------------------------------------------
# Helpers - parse Excel files
# ---------------------------------------------------------------------------

def parse_excel_all_sheets(filepath: str, filename: str):
    """
    Read an .et / .xls / .xlsx file, iterate ALL sheets, and return:
      {
        "sheet_names": ["Sheet1", "Sheet2", ...],
        "sheets": {
          "Sheet1": {"columns": [...], "rows": [...]},
          "Sheet2": {"columns": [...], "rows": [...]},
        }
      }
    """
    ext = Path(filename).suffix.lower()
    sheet_names = []
    sheet_data = {}

    if ext in (".xlsx", ".xlsm"):
        wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
        for ws_name in wb.sheetnames:
            ws = wb[ws_name]
            rows = []
            for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
                if row_idx == 1:
                    # header row – skip
                    continue
                if not row or all(c is None or str(c).strip() == "" for c in row):
                    continue
                vals = [str(c).strip() if c is not None else "" for c in row[:3]]
                while len(vals) < 3:
                    vals.append("")
                rows.append({
                    "category": vals[0],
                    "name": vals[1],
                    "type": vals[2],
                })
            sheet_names.append(ws_name)
            sheet_data[ws_name] = {
                "columns": ["字段分类", "字段名称", "数据类别"],
                "rows": rows,
            }
        wb.close()

    elif ext in (".xls", ".et"):
        # xlrd can handle both .xls and .et (WPS uses the same OLE compound format)
        wb = xlrd.open_workbook(filepath)
        for ws_idx in range(wb.nsheets):
            ws = wb.sheet_by_index(ws_idx)
            ws_name = ws.name
            rows = []
            for row_idx in range(1, ws.nrows):  # skip header
                row_vals = ws.row_values(row_idx)
                if not row_vals or all(str(v).strip() == "" for v in row_vals):
                    continue
                vals = [str(v).strip() if v != "" else "" for v in row_vals[:3]]
                while len(vals) < 3:
                    vals.append("")
                rows.append({
                    "category": vals[0],
                    "name": vals[1],
                    "type": vals[2],
                })
            sheet_names.append(ws_name)
            sheet_data[ws_name] = {
                "columns": ["字段分类", "字段名称", "数据类别"],
                "rows": rows,
            }
    else:
        raise ValueError(f"不支持的文件格式: {ext}")

    return {"sheet_names": sheet_names, "sheets": sheet_data}


def validate_template(template):
    """Basic validation of the parsed template."""
    if not template or "rows" not in template or not template["rows"]:
        return False, "表格数据为空或格式不正确"
    valid_types = {"文本", "数据", "日期", "附件"}
    for i, row in enumerate(template["rows"], start=2):
        if not row.get("name"):
            return False, f"第{i}行: 字段名称为空"
        if row.get("type") not in valid_types:
            return False, f"第{i}行: 数据类别 '{row.get('type')}' 无效，应为 文本/数据/日期/附件"
    return True, ""


# ---------------------------------------------------------------------------
# API - Template (导入任务数据格式)
# ---------------------------------------------------------------------------

@app.route("/api/template/upload", methods=["POST"])
def upload_template():
    """Upload and parse a task-data-format file (.et/.xls/.xlsx) with multi-sheet support."""
    global current_workbook, current_sheet_name

    if "file" not in request.files:
        return jsonify({"success": False, "message": "未选择文件"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"success": False, "message": "文件名为空"}), 400

    ext = Path(file.filename).suffix.lower()
    if ext not in (".xlsx", ".xls", ".xlsm", ".et"):
        return jsonify({"success": False, "message": f"不支持的文件格式: {ext}"}), 400

    # Save to temp
    save_name = f"{uuid.uuid4()}{ext}"
    save_path = UPLOADS_DIR / save_name
    file.save(str(save_path))

    try:
        result = parse_excel_all_sheets(str(save_path), file.filename)
        sheet_names = result["sheet_names"]
        sheets = result["sheets"]

        if not sheet_names:
            return jsonify({"success": False, "message": "文件中未找到任何有效 Sheet"}), 400

        # Validate each sheet's template; report errors with sheet name context
        for sname in sheet_names:
            ok, msg = validate_template(sheets[sname])
            if not ok:
                if len(sheet_names) > 1:
                    return jsonify({"success": False, "message": f"Sheet '{sname}': {msg}"}), 400
                else:
                    return jsonify({"success": False, "message": msg}), 400

        # Reset all state and initialize per-sheet data
        reset_state()
        for sname in sheet_names:
            current_workbook["sheets"][sname] = {
                "template": sheets[sname],
                "data": {},
                "attachment_files": {},
            }
        current_workbook["sheet_names"] = sheet_names
        current_sheet_name = sheet_names[0]

        # Build response
        first_sheet = sheets[sheet_names[0]]
        total_fields = sum(len(sheets[s]["rows"]) for s in sheet_names)
        return jsonify({
            "success": True,
            "message": f"成功导入模板: {file.filename}，{len(sheet_names)} 个 Sheet，共 {total_fields} 个字段",
            "template": first_sheet,
            "sheet_names": sheet_names,
            "current_sheet_name": current_sheet_name,
            "data": {},
            "attachments": {},
        })
    except Exception as e:
        return jsonify({"success": False, "message": f"解析文件出错: {str(e)}"}), 500
    finally:
        # Clean up temp file
        try:
            os.remove(str(save_path))
        except Exception:
            pass


@app.route("/api/template/current", methods=["GET"])
def get_current_template():
    """Get the currently loaded template and sheet info."""
    global current_workbook, current_sheet_name
    if not current_workbook["sheets"]:
        return jsonify({"success": False, "message": "未加载模板"}), 404
    template = _get_current_template()
    return jsonify({
        "success": True,
        "template": template,
        "sheet_names": current_workbook["sheet_names"],
        "current_sheet_name": current_sheet_name,
    })


# ---------------------------------------------------------------------------
# API - Sheet switching (切换Sheet)
# ---------------------------------------------------------------------------

@app.route("/api/sheet/switch", methods=["POST"])
def switch_sheet():
    """Switch active sheet and return its data."""
    global current_sheet_name
    sheet_name = (request.json or {}).get("sheet_name", "").strip()
    if not sheet_name or sheet_name not in current_workbook.get("sheets", {}):
        return jsonify({"success": False, "message": "Sheet 不存在"}), 400
    # 切换到目标 sheet
    current_sheet_name = sheet_name
    state = _current_sheet_state()
    return jsonify({
        "success": True,
        "sheet_name": sheet_name,
        "template": state["template"],
        "data": state["data"],
        "attachments": {
            k: [s["original_name"] for s in v]
            for k, v in state["attachment_files"].items()
        },
    })


# ---------------------------------------------------------------------------
# API - Attachments (附件上传)
# ---------------------------------------------------------------------------

@app.route("/api/attachment/upload", methods=["POST"])
def upload_attachment():
    """Upload an attachment for a specific field."""
    field_id = request.form.get("field_id", "").strip()
    if not field_id:
        return jsonify({"success": False, "message": "缺少 field_id"}), 400

    if "files" not in request.files:
        return jsonify({"success": False, "message": "未选择文件"}), 400

    files = request.files.getlist("files")
    if not files:
        return jsonify({"success": False, "message": "未选择文件"}), 400

    saved = []
    for f in files:
        if f.filename == "":
            continue
        ext = Path(f.filename).suffix
        stored_name = f"{uuid.uuid4()}{ext}"
        stored_path = ATTACHMENTS_DIR / stored_name
        f.save(str(stored_path))
        saved.append({
            "original_name": f.filename,
            "stored_name": stored_name,
        })

    state = _current_sheet_state()
    if state is None:
        return jsonify({"success": False, "message": "未加载模板"}), 400
    af = state["attachment_files"]
    if field_id not in af:
        af[field_id] = []
    af[field_id].extend(saved)

    return jsonify({
        "success": True,
        "message": f"成功上传 {len(saved)} 个文件",
        "files": [s["original_name"] for s in saved],
        "field_id": field_id,
        "all_files": [s["original_name"] for s in af[field_id]],
    })


@app.route("/api/attachment/list/<field_id>", methods=["GET"])
def list_attachments(field_id):
    """List attachments for a field."""
    state = _current_sheet_state()
    af = state["attachment_files"] if state else {}
    files = [s["original_name"] for s in af.get(field_id, [])]
    return jsonify({"success": True, "field_id": field_id, "files": files})


@app.route("/api/attachment/remove", methods=["POST"])
def remove_attachment():
    """Remove a specific attachment."""
    field_id = (request.json or {}).get("field_id", "").strip()
    filename = (request.json or {}).get("filename", "").strip()
    if not field_id or not filename:
        return jsonify({"success": False, "message": "参数不完整"}), 400

    state = _current_sheet_state()
    if state is None:
        return jsonify({"success": False, "message": "未加载模板"}), 400
    af = state["attachment_files"]
    if field_id not in af:
        return jsonify({"success": False, "message": "该字段无附件"}), 404

    old_list = af[field_id]
    removed = None
    new_list = []
    for item in old_list:
        if item["original_name"] == filename:
            removed = item
            # Delete the stored file
            try:
                os.remove(str(ATTACHMENTS_DIR / item["stored_name"]))
            except Exception:
                pass
        else:
            new_list.append(item)

    if removed is None:
        return jsonify({"success": False, "message": f"未找到附件: {filename}"}), 404

    af[field_id] = new_list
    return jsonify({
        "success": True,
        "message": f"已删除: {filename}",
        "all_files": [s["original_name"] for s in new_list],
    })


# ---------------------------------------------------------------------------
# API - Save / load field data
# ---------------------------------------------------------------------------

@app.route("/api/data/save", methods=["POST"])
def save_data():
    """Save text/data field values to current sheet."""
    payload = request.json
    if not payload or "data" not in payload:
        return jsonify({"success": False, "message": "缺少数据"}), 400
    state = _current_sheet_state()
    if state is None:
        return jsonify({"success": False, "message": "未加载模板"}), 400
    state["data"].update(payload["data"])
    return jsonify({"success": True, "message": "数据已暂存"})


@app.route("/api/data/current", methods=["GET"])
def get_current_data():
    """Get all current data and attachment info for current sheet."""
    state = _current_sheet_state()
    if state is None:
        return jsonify({"success": True, "data": {}, "attachments": {}})
    return jsonify({
        "success": True,
        "data": state["data"],
        "attachments": {
            k: [s["original_name"] for s in v]
            for k, v in state["attachment_files"].items()
        },
    })


# ---------------------------------------------------------------------------
# API - Export data package (导出数据包)
# ---------------------------------------------------------------------------

@app.route("/api/export", methods=["POST"])
def export_data_package():
    """Export current sheet's data as a .zip data package."""
    global current_workbook, current_sheet_name

    state = _current_sheet_state()
    if state is None:
        return jsonify({"success": False, "message": "未加载模板，无法导出"}), 400

    template = state["template"]
    data = state["data"]
    af = state["attachment_files"]

    # Prepare metadata
    metadata = {
        "version": "1.0",
        "export_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "template": template,
        "sheet_name": current_sheet_name,
    }

    # Prepare data structure
    export_data = {}
    for row in template["rows"]:
        field_id = f"{row['category']}|{row['name']}"
        field_info = {
            "category": row["category"],
            "name": row["name"],
            "type": row["type"],
        }
        if row["type"] == "附件":
            files = af.get(field_id, [])
            field_info["attachments"] = [f["original_name"] for f in files]
        else:
            field_info["value"] = data.get(field_id, "")
        export_data[field_id] = field_info

    # Create zip - 命名规则: 任务名称_数据_导出日期
    safe_sheet = current_sheet_name.replace("/", "_").replace("\\", "_") if current_sheet_name else "sheet"
    export_date = datetime.now().strftime("%Y%m%d")
    zip_name = f"{safe_sheet}_数据_{export_date}.zip"
    zip_path = EXPORTS_DIR / zip_name

    with zipfile.ZipFile(str(zip_path), "w", zipfile.ZIP_DEFLATED) as zf:
        # Write metadata.json
        zf.writestr("metadata.json", json.dumps(metadata, ensure_ascii=False, indent=2))
        # Write data.json
        zf.writestr("data.json", json.dumps(export_data, ensure_ascii=False, indent=2))
        # Write attachments
        for field_id, files in af.items():
            for f in files:
                src = ATTACHMENTS_DIR / f["stored_name"]
                if src.exists():
                    zf.write(str(src), f"attachments/{field_id}/{f['original_name']}")

    return send_file(
        str(zip_path),
        as_attachment=True,
        download_name=zip_name,
        mimetype="application/zip",
    )


# ---------------------------------------------------------------------------
# API - Import data package (导入数据包)
# ---------------------------------------------------------------------------

@app.route("/api/import", methods=["POST"])
def import_data_package():
    """Import a previously exported data package (.zip)."""
    global current_workbook, current_sheet_name

    if "file" not in request.files:
        return jsonify({"success": False, "message": "未选择文件"}), 400

    file = request.files["file"]
    if not file.filename.lower().endswith(".zip"):
        return jsonify({"success": False, "message": "仅支持 .zip 数据包文件"}), 400

    # Save to temp
    tmp_path = UPLOADS_DIR / f"import_{uuid.uuid4()}.zip"
    file.save(str(tmp_path))

    try:
        with zipfile.ZipFile(str(tmp_path), "r") as zf:
            # Validate contents
            names = zf.namelist()
            if "metadata.json" not in names or "data.json" not in names:
                return jsonify({"success": False, "message": "无效的数据包: 缺少 metadata.json 或 data.json"}), 400

            # Read metadata
            metadata = json.loads(zf.read("metadata.json").decode("utf-8"))
            # Read data
            imported_data = json.loads(zf.read("data.json").decode("utf-8"))

        # Determine sheet name: use metadata's sheet_name, or default
        sheet_name = metadata.get("sheet_name", "Sheet1")
        template = metadata.get("template")
        if template is None:
            return jsonify({"success": False, "message": "数据包中缺少模板信息"}), 400

        # 合并模式: 如果任务名称已存在则更新数据，否则新增任务
        is_new_sheet = sheet_name not in current_workbook.get("sheets", {})

        if not current_workbook.get("sheets"):
            # 首次加载，初始化工作簿
            current_workbook["sheet_names"] = [sheet_name]
        elif is_new_sheet:
            # 新增任务到现有工作簿
            current_workbook["sheet_names"].append(sheet_name)

        # 创建/更新目标 sheet 状态
        current_workbook["sheets"][sheet_name] = {
            "template": template,
            "data": {},
            "attachment_files": {},
        }
        current_sheet_name = sheet_name
        state = _current_sheet_state()

        # Load data and attachments from the zip
        for field_id, info in imported_data.items():
            if info.get("type") == "附件":
                attachments = info.get("attachments", [])
                if attachments:
                    # Extract attachment files
                    saved = []
                    for fname in attachments:
                        zip_member = f"attachments/{field_id}/{fname}"
                        with zipfile.ZipFile(str(tmp_path), "r") as zf:
                            if zip_member in zf.namelist():
                                ext = Path(fname).suffix
                                stored_name = f"{uuid.uuid4()}{ext}"
                                stored_path = ATTACHMENTS_DIR / stored_name
                                # Extract to attachments dir
                                source = zf.open(zip_member)
                                with open(str(stored_path), "wb") as dst:
                                    dst.write(source.read())
                                saved.append({
                                    "original_name": fname,
                                    "stored_name": stored_name,
                                })
                    state["attachment_files"][field_id] = saved
            else:
                state["data"][field_id] = info.get("value", "")

        return jsonify({
            "success": True,
            "message": f"成功导入数据包到任务 '{sheet_name}'，共 {len(template['rows'])} 个字段",
            "template": template,
            "sheet_names": current_workbook["sheet_names"],
            "current_sheet_name": sheet_name,
            "data": state["data"],
            "attachments": {
                k: [s["original_name"] for s in v]
                for k, v in state["attachment_files"].items()
            },
        })
    except json.JSONDecodeError as e:
        return jsonify({"success": False, "message": f"JSON 解析错误: {str(e)}"}), 400
    except Exception as e:
        return jsonify({"success": False, "message": f"导入失败: {str(e)}"}), 500
    finally:
        try:
            os.remove(str(tmp_path))
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Frontend route
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="项目数据采集软件")
    parser.add_argument("--port", type=int, default=8765, help="服务端口 (默认: 8765)")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="绑定地址 (默认: 127.0.0.1)")
    args = parser.parse_args()

    print(f"""
╔══════════════════════════════════════════════╗
║     项目数据采集软件  V1.0.0.0              ║
║     Offline Data Collector                  ║
╠══════════════════════════════════════════════╣
║  访问地址: http://{args.host}:{args.port}        ║
║  按 Ctrl+C 停止服务                         ║
╚══════════════════════════════════════════════╝
    """)
    app.run(host=args.host, port=args.port, debug=False)
