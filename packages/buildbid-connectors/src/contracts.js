"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.connectors = exports.bluebeamConnector = exports.sageConnector = exports.procoreConnector = exports.excelConnector = exports.sharepointConnector = exports.outlookConnector = void 0;
// Outlook
exports.outlookConnector = {
    id: 'outlook-v1',
    provider: 'Outlook',
    version: '1.0.0',
    tools: [
        {
            name: 'send_email',
            description: 'Send an email via Outlook',
            parameters: { to: 'string', subject: 'string', body: 'string' },
            handler: async () => ({ status: 'success' })
        },
        {
            name: 'read_emails',
            description: 'Read recent emails',
            parameters: { folder: 'string', limit: 'number' },
            handler: async () => ({ emails: [] })
        }
    ]
};
// SharePoint
exports.sharepointConnector = {
    id: 'sharepoint-v1',
    provider: 'SharePoint',
    version: '1.0.0',
    tools: [
        {
            name: 'upload_document',
            description: 'Upload a document to SharePoint',
            parameters: { path: 'string', content: 'string' },
            handler: async () => ({ status: 'success' })
        }
    ]
};
// Excel
exports.excelConnector = {
    id: 'excel-v1',
    provider: 'Excel',
    version: '1.0.0',
    tools: [
        {
            name: 'read_sheet',
            description: 'Read data from an Excel sheet',
            parameters: { file: 'string', range: 'string' },
            handler: async () => ({ data: [] })
        }
    ]
};
// Procore
exports.procoreConnector = {
    id: 'procore-v1',
    provider: 'Procore',
    version: '1.0.0',
    tools: [
        {
            name: 'get_rfi',
            description: 'Get an RFI from Procore',
            parameters: { projectId: 'string', rfiId: 'string' },
            handler: async () => ({ rfi: null })
        },
        {
            name: 'create_submittal',
            description: 'Create a submittal in Procore',
            parameters: { projectId: 'string', specSection: 'string', title: 'string' },
            handler: async () => ({ status: 'success' })
        }
    ]
};
// Sage
exports.sageConnector = {
    id: 'sage-v1',
    provider: 'Sage',
    version: '1.0.0',
    tools: [
        {
            name: 'get_job_cost',
            description: 'Get job cost details from Sage',
            parameters: { jobId: 'string' },
            handler: async () => ({ cost: 0 })
        }
    ]
};
// Bluebeam
exports.bluebeamConnector = {
    id: 'bluebeam-v1',
    provider: 'Bluebeam',
    version: '1.0.0',
    tools: [
        {
            name: 'get_markups',
            description: 'Retrieve markups from a Bluebeam session',
            parameters: { sessionId: 'string', documentId: 'string' },
            handler: async () => ({ markups: [] })
        }
    ]
};
exports.connectors = {
    outlook: exports.outlookConnector,
    sharepoint: exports.sharepointConnector,
    excel: exports.excelConnector,
    procore: exports.procoreConnector,
    sage: exports.sageConnector,
    bluebeam: exports.bluebeamConnector
};
//# sourceMappingURL=contracts.js.map