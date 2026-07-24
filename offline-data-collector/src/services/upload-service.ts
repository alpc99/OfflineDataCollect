import fs from 'fs';
import path from 'path';

export class UploadService {
    private uploadDir: string;

    constructor() {
        this.uploadDir = path.join(__dirname, '../../assets/attachments');
        this.ensureUploadDirExists();
    }

    private ensureUploadDirExists() {
        if (!fs.existsSync(this.uploadDir)) {
            fs.mkdirSync(this.uploadDir, { recursive: true });
        }
    }

    public uploadFile(file: Express.Multer.File): string {
        const filePath = path.join(this.uploadDir, file.originalname);
        fs.writeFileSync(filePath, file.buffer);
        return filePath;
    }

    public getUploadedFiles(): string[] {
        return fs.readdirSync(this.uploadDir).map(file => path.join(this.uploadDir, file));
    }
}