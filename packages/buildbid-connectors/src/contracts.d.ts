export interface McpToolContract {
    name: string;
    description: string;
    parameters: Record<string, any>;
    handler: (args: any) => Promise<any>;
}
export interface Connector {
    id: string;
    provider: string;
    version: string;
    tools: McpToolContract[];
}
export declare const outlookConnector: Connector;
export declare const sharepointConnector: Connector;
export declare const excelConnector: Connector;
export declare const procoreConnector: Connector;
export declare const sageConnector: Connector;
export declare const bluebeamConnector: Connector;
export declare const connectors: Record<string, Connector>;
//# sourceMappingURL=contracts.d.ts.map