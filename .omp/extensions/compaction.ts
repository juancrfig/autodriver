import { readFile } from "node:fs/promises";
import { join } from "node:path";
import type { ExtensionAPI } from "@oh-my-pi/pi-coding-agent";

// The Root Session's own compaction prompt. It is read on every compaction, so an edit applies without a restart.
const PROMPT_PATH = join(import.meta.dir, "..", "..", "root", "compaction.md");

export default function rootCompaction(pi: ExtensionAPI) {
	pi.on("session.compacting", async () => {
		const prompt = await readFile(PROMPT_PATH, "utf8");
		const version = prompt.match(/<!--\s*(root compaction v\d+)\s*-->/)?.[1] ?? "unknown";
		return { prompt, preserveData: { compactionPrompt: version } };
	});
}
