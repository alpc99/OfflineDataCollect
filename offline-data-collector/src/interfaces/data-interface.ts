export interface DataField {
    name: string;
    type: string;
    required: boolean;
    validation?: (value: any) => boolean;
}

export interface DataInterface {
    fields: DataField[];
    validate(data: Record<string, any>): boolean;
}