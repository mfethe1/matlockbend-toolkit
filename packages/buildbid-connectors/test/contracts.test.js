"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const contracts_1 = require("../src/contracts");
describe('BuildBid Connector Abstractions', () => {
    const expectedConnectors = ['outlook', 'sharepoint', 'excel', 'procore', 'sage', 'bluebeam'];
    it('should define all required connectors', () => {
        expectedConnectors.forEach(provider => {
            expect(contracts_1.connectors[provider]).toBeDefined();
            expect(contracts_1.connectors[provider].provider.toLowerCase()).toBe(provider);
            expect(contracts_1.connectors[provider].tools.length).toBeGreaterThan(0);
        });
    });
    it('should define valid MCP-style tools for Procore', async () => {
        const procore = contracts_1.connectors['procore'];
        expect(procore.tools).toEqual(expect.arrayContaining([
            expect.objectContaining({
                name: 'get_rfi',
                parameters: expect.any(Object)
            })
        ]));
        const rfiTool = procore.tools.find(t => t.name === 'get_rfi');
        expect(rfiTool).toBeDefined();
        if (rfiTool) {
            const result = await rfiTool.handler({ projectId: '123', rfiId: '456' });
            expect(result).toHaveProperty('rfi');
        }
    });
});
//# sourceMappingURL=contracts.test.js.map