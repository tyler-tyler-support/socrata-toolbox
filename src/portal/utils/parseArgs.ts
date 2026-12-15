/** Split a command-line style string into args, honouring single and double quotes. */
export function parseArgs(input: string): string[] {
  const matches = input.match(/"[^"]*"|'[^']*'|\S+/g) ?? [];
  return matches.map((a) => a.replace(/^(["'])(.*)\1$/, '$2'));
}
