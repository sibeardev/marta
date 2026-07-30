<script lang="ts">
	import type { ContextChunk } from '$lib/types';
	import { Button } from '$lib/components/ui/button/index.js';

	const PREVIEW_CHARS = 280;

	let { chunk }: { chunk: ContextChunk } = $props();

	let expanded = $state(false);

	const scorePercent = $derived(Math.round(Math.min(Math.max(chunk.score, 0), 1) * 100));
	const needsTruncate = $derived(chunk.text.length > PREVIEW_CHARS);
	const displayText = $derived(
		expanded || !needsTruncate ? chunk.text : `${chunk.text.slice(0, PREVIEW_CHARS).trimEnd()}…`
	);
</script>

<article class="space-y-3 rounded-xl border border-border bg-card/50 p-4">
	<div class="flex flex-wrap items-start justify-between gap-3">
		<div class="min-w-0 space-y-1">
			<p class="truncate font-medium">{chunk.document_title ?? 'Untitled document'}</p>
			<p class="text-xs text-muted-foreground">
				chunk #{chunk.chunk_index}
				{#if chunk.page_number != null}
					· page {chunk.page_number}
				{/if}
			</p>
		</div>
		<div class="w-28 shrink-0 space-y-1">
			<div class="flex items-center justify-between text-xs">
				<span class="text-muted-foreground">score</span>
				<span class="font-mono tabular-nums">{chunk.score.toFixed(3)}</span>
			</div>
			<div class="h-1.5 overflow-hidden rounded-full bg-muted" aria-hidden="true">
				<div class="h-full rounded-full bg-primary" style:width={`${scorePercent}%`}></div>
			</div>
		</div>
	</div>

	<p class="text-sm text-pretty whitespace-pre-wrap">{displayText}</p>

	{#if needsTruncate}
		<Button variant="ghost" size="sm" class="h-8 px-2" onclick={() => (expanded = !expanded)}>
			{expanded ? 'Show less' : 'Show more'}
		</Button>
	{/if}
</article>
