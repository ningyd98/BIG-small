// 各测试组串行启动自己的 Playwright 服务，并分别保存 JUnit 结果。
import { spawnSync } from "node:child_process";
import console from "node:console";
import path from "node:path";
import process from "node:process";

function runPlaywright(args, env) {
  const result = spawnSync("playwright", ["test", ...args], {
    env,
    stdio: "inherit",
  });
  if (result.error) console.error(result.error.message);
  return result.status ?? 1;
}

const args = process.argv.slice(2);
if (args.length > 0) {
  process.exit(runPlaywright(args, process.env));
}

const groups = [
  ["console", "playwright.config.ts"],
  ["research", "playwright.research.config.ts"],
  ["rgbd", "playwright.rgbd.config.ts"],
];
let failed = false;
for (const [group, config] of groups) {
  const env = {
    ...process.env,
    PLAYWRIGHT_JUNIT_OUTPUT_FILE: path.resolve("test-results", `${group}.xml`),
  };
  if (env.BIGSMALL_E2E_ARTIFACT_ROOT) {
    env.BIGSMALL_E2E_ARTIFACT_ROOT = path.resolve(
      env.BIGSMALL_E2E_ARTIFACT_ROOT,
      group,
    );
  }
  const status = runPlaywright(
    ["--config", config, "--reporter=line,junit", "--workers=1"],
    env,
  );
  console.log(`Playwright ${group} exited ${status}`);
  if (status !== 0) failed = true;
}
process.exitCode = failed ? 1 : 0;
