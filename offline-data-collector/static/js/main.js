/* ============================================================
   离线数据采集软件 - Frontend Logic
   ============================================================ */

// ----------  DOM References ----------
const btnImportTemplate = document.getElementById('btnImportTemplate');
const btnImportPackage = document.getElementById('btnImportPackage');
const btnExport = document.getElementById('btnExport');
const btnExportBottom = document.getElementById('btnExportBottom');
const btnSaveDraft = document.getElementById('btnSaveDraft');
const fileTemplateInput = document.getElementById('fileTemplateInput');
const filePackageInput = document.getElementById('filePackageInput');
const emptyState = document.getElementById('emptyState');
const dataForm = document.getElementById('dataForm');
const formSections = document.getElementById('formSections');
const loadingState = document.getElementById('loadingState');
const toastContainer = document.getElementById('toastContainer');
const taskSidebar = document.getElementById('taskSidebar');
const taskList = document.getElementById('taskList');

// ----------  State ----------
let currentTemplate = null;
let currentData = {};      // field_id -> value
let currentAttachments = {}; // field_id -> [filename, ...]

// Multi-sheet state
let sheetNames = [];
let currentSheetName = null;

// ----------  Utility ----------
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    toastContainer.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transition = 'opacity 0.3s';
        setTimeout(() => toast.remove(), 300);
    }, 3500);
}

function showLoading() {
    emptyState.style.display = 'none';
    dataForm.style.display = 'none';
    loadingState.style.display = 'block';
}

function hideLoading() {
    loadingState.style.display = 'none';
}

function showEmptyState() {
    loadingState.style.display = 'none';
    dataForm.style.display = 'none';
    emptyState.style.display = 'block';
    btnExport.disabled = true;
    taskSidebar.style.display = 'none';
}

function showDataForm() {
    loadingState.style.display = 'none';
    emptyState.style.display = 'none';
    dataForm.style.display = 'flex';
    btnExport.disabled = false;
}

function getFieldId(category, name) {
    return `${category}|${name}`;
}

// ----------  Render Form ----------
function renderForm(template) {
    formSections.innerHTML = '';

    if (!template || !template.rows || template.rows.length === 0) {
        showEmptyState();
        return;
    }

    // Group rows by category
    const groups = {};
    template.rows.forEach(row => {
        const cat = row.category || '默认分类';
        if (!groups[cat]) groups[cat] = [];
        groups[cat].push(row);
    });

    // Render each category as a card
    Object.entries(groups).forEach(([category, rows]) => {
        const card = document.createElement('div');
        card.className = 'section-card';

        const header = document.createElement('div');
        header.className = 'section-header';
        header.innerHTML = `<span class="icon">📌</span>${escapeHtml(category)}`;
        card.appendChild(header);

        const body = document.createElement('div');
        body.className = 'section-body';

        rows.forEach(row => {
            const fieldId = getFieldId(row.category, row.name);
            const fieldRow = document.createElement('div');
            fieldRow.className = 'field-row';

            // Label
            const label = document.createElement('div');
            label.className = 'field-label';
            const typeClass = row.type === '文本' ? 'text' :
                              row.type === '数据' ? 'data' :
                              row.type === '日期' ? 'date' : 'attach';
            label.innerHTML = `
                <div class="name">${escapeHtml(row.name)}</div>
                <span class="type-badge ${typeClass}">${escapeHtml(row.type)}</span>
            `;
            fieldRow.appendChild(label);

            // Control
            const control = document.createElement('div');
            control.className = 'field-control';

            if (row.type === '文本') {
                const input = document.createElement('textarea');
                input.placeholder = `请输入${escapeHtml(row.name)}`;
                input.setAttribute('data-field-id', fieldId);
                input.value = currentData[fieldId] || '';
                input.addEventListener('input', () => {
                    currentData[fieldId] = input.value;
                });
                control.appendChild(input);
            } else if (row.type === '数据') {
                const input = document.createElement('input');
                input.type = 'text';
                input.placeholder = `请输入${escapeHtml(row.name)}（支持数值格式）`;
                input.setAttribute('data-field-id', fieldId);
                input.value = currentData[fieldId] || '';
                input.addEventListener('input', () => {
                    currentData[fieldId] = input.value;
                });
                control.appendChild(input);
            } else if (row.type === '日期') {
                const input = document.createElement('input');
                input.type = 'text';
                input.readOnly = true;
                input.placeholder = '点击选择日期';
                input.className = 'date-picker-input';
                input.setAttribute('data-field-id', fieldId);
                input.value = currentData[fieldId] || '';
                input.addEventListener('click', function() {
                    // 创建隐藏的 date input 用于弹出日历
                    const datePicker = document.createElement('input');
                    datePicker.type = 'date';
                    datePicker.style.position = 'absolute';
                    datePicker.style.opacity = '0';
                    datePicker.style.width = '0';
                    datePicker.style.height = '0';
                    datePicker.style.pointerEvents = 'none';
                    document.body.appendChild(datePicker);
                    if (input.value) {
                        datePicker.value = input.value;
                    }
                    // 使用 showPicker() 弹出日历（支持 Chrome/Edge）
                    if (typeof datePicker.showPicker === 'function') {
                        datePicker.showPicker();
                    } else {
                        datePicker.click();
                    }
                    datePicker.addEventListener('change', () => {
                        input.value = datePicker.value;
                        currentData[fieldId] = datePicker.value;
                    });
                    datePicker.addEventListener('blur', () => {
                        setTimeout(() => {
                            if (document.body.contains(datePicker)) {
                                datePicker.remove();
                            }
                        }, 200);
                    });
                    // 确保 picker 被移除（某些浏览器 blur 不触发）
                    const cleanup = () => {
                        setTimeout(() => {
                            if (document.body.contains(datePicker)) {
                                datePicker.remove();
                            }
                        }, 500);
                    };
                    datePicker.addEventListener('change', cleanup);
                });
                control.appendChild(input);
            } else if (row.type === '附件') {
                const attachArea = document.createElement('div');
                attachArea.className = 'attachment-area';

                // Upload button
                const uploadBtn = document.createElement('button');
                uploadBtn.className = 'btn-attach';
                uploadBtn.textContent = '📎 选择文件上传';
                uploadBtn.addEventListener('click', () => {
                    openAttachmentPicker(fieldId);
                });

                // Attachment list
                const attachList = document.createElement('div');
                attachList.className = 'attachment-list';
                attachList.setAttribute('data-field-id', fieldId);

                // Render existing attachments
                const existingFiles = currentAttachments[fieldId] || [];
                existingFiles.forEach(fname => {
                    attachList.appendChild(createAttachmentItem(fieldId, fname));
                });

                attachArea.appendChild(uploadBtn);
                attachArea.appendChild(attachList);
                control.appendChild(attachArea);
            }

            fieldRow.appendChild(control);
            body.appendChild(fieldRow);
        });

        card.appendChild(body);
        formSections.appendChild(card);
    });

    showDataForm();
}

function createAttachmentItem(fieldId, filename) {
    const item = document.createElement('div');
    item.className = 'attachment-item';
    item.innerHTML = `
        <span class="file-icon">📄</span>
        <span>${escapeHtml(filename)}</span>
        <button class="remove-attach" title="移除" data-filename="${escapeHtml(filename)}">×</button>
    `;
    item.querySelector('.remove-attach').addEventListener('click', async () => {
        await removeAttachment(fieldId, filename);
    });
    return item;
}

// ----------  Attachment Handling ----------
let currentAttachmentFieldId = null;

function openAttachmentPicker(fieldId) {
    currentAttachmentFieldId = fieldId;
    const input = document.createElement('input');
    input.type = 'file';
    input.multiple = true;
    input.addEventListener('change', async (e) => {
        if (e.target.files.length > 0) {
            await uploadAttachments(fieldId, e.target.files);
        }
    });
    input.click();
}

async function uploadAttachments(fieldId, files) {
    const formData = new FormData();
    formData.append('field_id', fieldId);
    for (const f of files) {
        formData.append('files', f);
    }

    try {
        const resp = await fetch('/api/attachment/upload', {
            method: 'POST',
            body: formData,
        });
        const result = await resp.json();
        if (result.success) {
            currentAttachments[fieldId] = result.all_files;
            refreshAttachmentList(fieldId);
            showToast(`成功上传附件: ${result.files.join(', ')}`, 'success');
        } else {
            showToast(result.message, 'error');
        }
    } catch (err) {
        showToast(`上传失败: ${err.message}`, 'error');
    }
}

function refreshAttachmentList(fieldId) {
    const list = document.querySelector(`.attachment-list[data-field-id="${CSS.escape(fieldId)}"]`);
    if (!list) return;
    list.innerHTML = '';
    const files = currentAttachments[fieldId] || [];
    files.forEach(fname => {
        list.appendChild(createAttachmentItem(fieldId, fname));
    });
}

async function removeAttachment(fieldId, filename) {
    try {
        const resp = await fetch('/api/attachment/remove', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ field_id: fieldId, filename }),
        });
        const result = await resp.json();
        if (result.success) {
            currentAttachments[fieldId] = result.all_files;
            refreshAttachmentList(fieldId);
            showToast(`已删除: ${filename}`, 'info');
        } else {
            showToast(result.message, 'error');
        }
    } catch (err) {
        showToast(`删除失败: ${err.message}`, 'error');
    }
}

// ----------  Save Draft ----------
async function saveDraft() {
    const resp = await fetch('/api/data/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ data: currentData }),
    });
    const result = await resp.json();
    if (result.success) {
        showToast('数据已暂存', 'success');
    }
}

// ----------  Import Template ----------
btnImportTemplate.addEventListener('click', () => {
    fileTemplateInput.click();
});

// Empty state button also triggers import
const btnEmptyImport = document.getElementById('btnEmptyImport');
if (btnEmptyImport) {
    btnEmptyImport.addEventListener('click', () => {
        fileTemplateInput.click();
    });
}

fileTemplateInput.addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    showLoading();
    const formData = new FormData();
    formData.append('file', file);

    try {
        const resp = await fetch('/api/template/upload', {
            method: 'POST',
            body: formData,
        });
        const result = await resp.json();
        if (result.success) {
            // Multi-sheet support
            sheetNames = result.sheet_names || [];
            currentSheetName = result.current_sheet_name || (sheetNames.length > 0 ? sheetNames[0] : null);
            currentTemplate = result.template;
            currentData = result.data || {};
            currentAttachments = result.attachments || {};
            renderForm(currentTemplate);
            renderTaskBar();
            showToast(result.message, 'success');
        } else {
            showToast(result.message, 'error');
            hideLoading();
            showEmptyState();
        }
    } catch (err) {
        showToast(`导入失败: ${err.message}`, 'error');
        hideLoading();
        showEmptyState();
    }

    // Reset file input
    fileTemplateInput.value = '';
});

// ----------  Import Data Package ----------
btnImportPackage.addEventListener('click', () => {
    filePackageInput.click();
});

filePackageInput.addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    showLoading();
    const formData = new FormData();
    formData.append('file', file);

    try {
        const resp = await fetch('/api/import', {
            method: 'POST',
            body: formData,
        });
        const result = await resp.json();
        if (result.success) {
            // Multi-sheet support
            sheetNames = result.sheet_names || [];
            currentSheetName = result.current_sheet_name || (sheetNames.length > 0 ? sheetNames[0] : null);
            currentTemplate = result.template;
            currentData = result.data || {};
            currentAttachments = result.attachments || {};
            renderForm(currentTemplate);
            renderTaskBar();
            showToast(result.message, 'success');
        } else {
            showToast(result.message, 'error');
            hideLoading();
            showEmptyState();
        }
    } catch (err) {
        showToast(`导入数据包失败: ${err.message}`, 'error');
        hideLoading();
        showEmptyState();
    }

    filePackageInput.value = '';
});

// ----------  Export Data Package ----------
async function exportPackage() {
    if (!currentTemplate) {
        showToast('请先导入采集任务', 'warning');
        return;
    }

    // Collect all field values from the DOM
    collectCurrentSheetData();

    // Save data first
    await saveDraft();

    // Trigger download
    try {
        const resp = await fetch('/api/export', { method: 'POST' });
        if (!resp.ok) {
            const errResult = await resp.json();
            showToast(errResult.message || '导出失败', 'error');
            return;
        }

        const blob = await resp.blob();
        const disposition = resp.headers.get('Content-Disposition');
        let filename = 'data_package.zip';
        if (disposition) {
            const match = disposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
            if (match && match[1]) {
                filename = match[1].replace(/['"]/g, '');
            }
        }

        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        showToast('数据包导出成功!', 'success');
    } catch (err) {
        showToast(`导出失败: ${err.message}`, 'error');
    }
}

btnExport.addEventListener('click', exportPackage);
btnExportBottom.addEventListener('click', exportPackage);

btnSaveDraft.addEventListener('click', async () => {
    collectCurrentSheetData();
    await saveDraft();
});

// ----------  Keyboard shortcut ----------
document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 's') {
        e.preventDefault();
        collectCurrentSheetData();
        saveDraft();
    }
});

// ----------  Task Sidebar ----------
function renderTaskBar() {
    if (!sheetNames || sheetNames.length <= 1) {
        taskSidebar.style.display = 'none';
        return;
    }
    taskSidebar.style.display = 'flex';
    taskList.innerHTML = '';
    sheetNames.forEach(name => {
        const item = document.createElement('div');
        item.className = 'task-item' + (name === currentSheetName ? ' active' : '');
        item.textContent = name;
        item.addEventListener('click', () => switchSheet(name));
        taskList.appendChild(item);
    });
}

async function switchSheet(sheetName) {
    if (sheetName === currentSheetName) return;

    // Collect current sheet data from DOM before switching
    collectCurrentSheetData();
    await saveDraft();

    try {
        const resp = await fetch('/api/sheet/switch', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ sheet_name: sheetName }),
        });
        const result = await resp.json();
        if (result.success) {
            currentSheetName = result.sheet_name;
            currentTemplate = result.template;
            currentData = result.data || {};
            currentAttachments = result.attachments || {};
            renderForm(currentTemplate);
            renderTaskBar();
        }
    } catch (err) {
        showToast(`切换任务失败: ${err.message}`, 'error');
    }
}

function collectCurrentSheetData() {
    document.querySelectorAll('[data-field-id]').forEach(el => {
        if (el.tagName === 'TEXTAREA' || el.tagName === 'INPUT') {
            currentData[el.getAttribute('data-field-id')] = el.value;
        }
    });
}

// ----------  Help Modal (使用说明) ----------
const appTitle = document.getElementById('appTitle');
const helpModal = document.getElementById('helpModal');
const btnCloseHelp = document.getElementById('btnCloseHelp');

if (appTitle && helpModal) {
    appTitle.addEventListener('click', () => {
        helpModal.style.display = 'flex';
    });

    btnCloseHelp.addEventListener('click', () => {
        helpModal.style.display = 'none';
    });

    // Click overlay background to close
    helpModal.addEventListener('click', (e) => {
        if (e.target === helpModal) {
            helpModal.style.display = 'none';
        }
    });

    // Close with Escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && helpModal.style.display !== 'none') {
            helpModal.style.display = 'none';
        }
    });
}

// ----------  Helper: escape HTML ----------
function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}
