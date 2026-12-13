// integrations/mcpAndConnectors.ts — MCP & Universal Connector Helpers

import { AyatClient } from '../services/ayatClient'

export interface McpServer {
  id: string
  name: string
  transport: string
  endpoint: string
  command: string
  enabled: boolean
  status: string
  tools: string[]
}

export async function fetchMcpServers(client: AyatClient): Promise<McpServer[]> {
  const res = await client.get<{ servers: McpServer[] }>('/api/mcp')
  return res.servers || []
}

export async function registerRestConnector(
  client: AyatClient,
  name: string,
  endpoint: string,
  tools: string[]
) {
  return client.post('/api/mcp', {
    name,
    transport: 'http',
    endpoint,
    command: 'rest_connector',
    tools,
  })
}
