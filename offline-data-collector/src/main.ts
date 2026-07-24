import { readFileSync } from 'fs';
import { join } from 'path';
import { DataService } from './services/data-service';
import { UploadService } from './services/upload-service';
import { HardwarePlatform } from './platforms/hardware';
import { SoftwarePlatform } from './platforms/software';

class OfflineDataCollector {
    private dataService: DataService;
    private uploadService: UploadService;
    private hardwarePlatform: HardwarePlatform;
    private softwarePlatform: SoftwarePlatform;
    private config: any;

    constructor() {
        this.loadConfig();
        this.dataService = new DataService(this.config);
        this.uploadService = new UploadService(this.config);
        this.hardwarePlatform = new HardwarePlatform(this.config);
        this.softwarePlatform = new SoftwarePlatform(this.config);
    }

    private loadConfig() {
        const configPath = join(__dirname, 'config', 'config.json');
        this.config = JSON.parse(readFileSync(configPath, 'utf-8'));
    }

    public start() {
        // Initialize services and platforms
        this.hardwarePlatform.initialize();
        this.softwarePlatform.initialize();
        console.log('Offline Data Collector started successfully.');
    }
}

const app = new OfflineDataCollector();
app.start();