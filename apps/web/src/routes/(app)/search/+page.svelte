<script lang="ts">
	import SearchIcon from '@lucide/svelte/icons/search';
	import EmptyState from '$lib/components/EmptyState.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
</script>

<PageHeader
	title="Search"
	description="Run a query and inspect retrieved chunks with similarity scores."
/>

<EmptyState
	icon={SearchIcon}
	title="Search is empty"
	description="Retrieval results UI will arrive in Phase 5."
/>
