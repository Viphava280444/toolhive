// Connect with the TypeScript SDK in both protocol modes and print what the client received. Usage: client.mjs <url>
import { Client, StreamableHTTPClientTransport } from '@modelcontextprotocol/client';

for (const mode of ['legacy', 'auto']) {
  const client = new Client({ name: 'verify', version: '1.0.0' }, { versionNegotiation: { mode } });
  await client.connect(new StreamableHTTPClientTransport(new URL(process.argv[2])));
  const { tools } = await client.listTools();
  console.log(JSON.stringify({
    client: `typescript ${mode}`, version: client.getNegotiatedProtocolVersion(),
    instructions: client.getInstructions() ?? null, tools: tools.map((tool) => tool.name).sort(),
  }));
  await client.close();
}
