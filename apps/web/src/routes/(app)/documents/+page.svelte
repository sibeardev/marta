<script lang="ts">
	import FileTextIcon from '@lucide/svelte/icons/file-text';
	import EmptyState from '$lib/components/EmptyState.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
</script>

<PageHeader
	title="Documents"
	description="Upload PDFs and follow indexing status from pending to ready."
/>

<EmptyState
	icon={FileTextIcon}
	title="No documents yet"
	description="Upload and pipeline status UI will arrive in Phase 4."
/>
