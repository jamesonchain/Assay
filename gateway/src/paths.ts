import { resolve } from "node:path";

export function resolveInvocationPath(
  path: string,
  initCwd: string | undefined = process.env.INIT_CWD,
  cwd: string = process.cwd(),
): string {
  return resolve(initCwd || cwd, path);
}
