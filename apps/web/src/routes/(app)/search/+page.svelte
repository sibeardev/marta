<script lang="ts">
	import { page } from '$app/state';
	import { onMount } from 'svelte';
	import SearchIcon from '@lucide/svelte/icons/search';
	import { ApiError } from '$lib/api/client';
	import { searchDocuments } from '$lib/api/search';
	import EmptyState from '$lib/components/EmptyState.svelte';
	import ErrorAlert from '$lib/components/ErrorAlert.svelte';
	import LoadingState from '$lib/components/LoadingState.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import SearchChunkCard from '$lib/components/SearchChunkCard.svelte';
	import { Button } from '$lib/components/ui/button/index.js';
	import { Input } from '$lib/components/ui/input/index.js';
	import { Label } from '$lib/components/ui/label/index.js';
	import type { ContextChunk } from '$lib/types';

	let query = $state('');
	let topKInput = $state<number | ''>('');
	let searchedQuery = $state<string | null>(null);
	let chunks = $state<ContextChunk[]>([]);
	let loading = $state(false);
	let errorMessage = $state<string | null>(null);

	function parseTopK(): number | null {
		if (topKInput === '') return null;
		const value = Number(topKInput);
		if (!Number.isInteger(value) || value < 1 || value > 50) {
			throw new Error('top_k must be an integer from 1 to 50');
		}
		return value;
	}

	async function runSearch(nextQuery = query): Promise<void> {
		const trimmed = nextQuery.trim();
		if (!trimmed) {
			errorMessage = 'Enter a search query';
			return;
		}

		loading = true;
		errorMessage = null;
		try {
			const top_k = parseTopK();
			const response = await searchDocuments({ query: trimmed, top_k });
			searchedQuery = response.query;
			chunks = response.chunks;
		} catch (err) {
			chunks = [];
			searchedQuery = trimmed;
			if (err instanceof ApiError || err instanceof Error) {
				errorMessage = err.message;
			} else {
				errorMessage = 'Search failed';
			}
		} finally {
			loading = false;
		}
	}

	function onSubmit(event: Event): void {
		event.preventDefault();
		void runSearch();
	}

	onMount(() => {
		const initial = page.url.searchParams.get('q');
		if (initial?.trim()) {
			query = initial;
			void runSearch(initial);
		}
	});
</script>

<PageHeader
	title="Search"
	description="Inspect retrieved chunks and similarity scores from the vector index."
/>

<form class="mb-8 grid gap-4 sm:grid-cols-[1fr_7rem_auto] sm:items-end" onsubmit={onSubmit}>
	<div class="space-y-1.5">
		<Label for="search-query">Query</Label>
		<Input
			id="search-query"
			type="search"
			placeholder="e.g. vacation policy"
			bind:value={query}
			disabled={loading}
			required
		/>
	</div>
	<div class="space-y-1.5">
		<Label for="search-top-k">top_k</Label>
		<Input
			id="search-top-k"
			type="number"
			min="1"
			max="50"
			placeholder="default"
			bind:value={topKInput}
			disabled={loading}
		/>
	</div>
	<Button type="submit" disabled={loading} class="sm:mb-0.5">
		{loading ? 'Searching…' : 'Search'}
	</Button>
</form>

{#if errorMessage}
	<div class="mb-6">
		<ErrorAlert title="Search error" message={errorMessage} />
	</div>
{/if}

{#if loading}
	<LoadingState label="Searching…" rows={5} />
{:else if searchedQuery === null}
	<EmptyState
		icon={SearchIcon}
		title="Run a retrieval query"
		description="Results show chunk text, metadata, and similarity score from Qdrant."
	/>
{:else if chunks.length === 0}
	<EmptyState
		icon={SearchIcon}
		title="No chunks found"
		description={`Nothing matched “${searchedQuery}”. Try another query or index more documents.`}
	/>
{:else}
	<div class="mb-4 flex items-center justify-between gap-3">
		<p class="text-sm text-muted-foreground">
			{chunks.length} chunk{chunks.length === 1 ? '' : 's'} for “{searchedQuery}”
		</p>
	</div>
	<ul class="space-y-3">
		{#each chunks as chunk, index (chunk.document_id + '-' + chunk.chunk_index + '-' + index)}
			<li>
				<SearchChunkCard {chunk} />
			</li>
		{/each}
	</ul>
{/if}
