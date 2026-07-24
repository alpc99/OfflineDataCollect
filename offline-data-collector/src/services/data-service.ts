import { DataInterface } from '../interfaces/data-interface';

export class DataService {
    private dataStore: DataInterface[] = [];

    constructor() {}

    public validateData(data: DataInterface): boolean {
        // Implement validation logic based on DataInterface structure
        return true; // Placeholder for actual validation
    }

    public formatData(data: DataInterface): DataInterface {
        // Implement formatting logic if necessary
        return data; // Placeholder for actual formatting
    }

    public saveData(data: DataInterface): void {
        if (this.validateData(data)) {
            const formattedData = this.formatData(data);
            this.dataStore.push(formattedData);
            // Implement logic to persist data if needed
        } else {
            throw new Error('Invalid data');
        }
    }

    public getData(): DataInterface[] {
        return this.dataStore;
    }
}