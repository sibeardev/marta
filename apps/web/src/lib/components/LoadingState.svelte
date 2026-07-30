<script lang="ts">
	import { Skeleton } from '$lib/components/ui/skeleton/index.js';

	const widths = ['w-full', 'w-5/6', 'w-2/3', 'w-1/2', 'w-1/3'] as const;

	let {
		label = 'Loading…',
		rows = 3
	}: {
		label?: string;
		rows?: number;
	} = $props();
</script>

<div class="space-y-3" role="status" aria-live="polite" aria-busy="true">
	<span class="sr-only">{label}</span>
	{#each Array.from({ length: rows }, (_, i) => i) as row (row)}
		<Skeleton class={`h-4 ${widths[row % widths.length]}`} />
	{/each}
</div>
