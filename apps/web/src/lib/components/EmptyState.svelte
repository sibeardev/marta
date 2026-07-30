<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { Component } from 'svelte';

	let {
		title,
		description,
		icon: Icon,
		action
	}: {
		title: string;
		description?: string;
		icon?: Component;
		action?: Snippet;
	} = $props();
</script>

<div
	class="flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed border-border/80 bg-card/40 px-6 py-16 text-center"
>
	{#if Icon}
		<div
			class="flex size-11 items-center justify-center rounded-full bg-muted text-muted-foreground"
		>
			<Icon class="size-5" aria-hidden="true" />
		</div>
	{/if}
	<div class="space-y-1">
		<p class="font-medium">{title}</p>
		{#if description}
			<p class="mx-auto max-w-md text-sm text-pretty text-muted-foreground">{description}</p>
		{/if}
	</div>
	{#if action}
		<div class="mt-2">
			{@render action()}
		</div>
	{/if}
</div>
