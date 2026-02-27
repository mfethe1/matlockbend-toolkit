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

// Outlook
export const outlookConnector: Connector = {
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
export const sharepointConnector: Connector = {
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
export const excelConnector: Connector = {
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
export const procoreConnector: Connector = {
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
export const sageConnector: Connector = {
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
export const bluebeamConnector: Connector = {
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

export const connectors: Record<string, Connector> = {
  outlook: outlookConnector,
  sharepoint: sharepointConnector,
  excel: excelConnector,
  procore: procoreConnector,
  sage: sageConnector,
  bluebeam: bluebeamConnector
};
