<script lang="ts">
	import MessageSquareIcon from '@lucide/svelte/icons/message-square';
	import EmptyState from '$lib/components/EmptyState.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
</script>

<PageHeader
	title="Chat"
	description="Ask questions about your documents. Streaming answers and citations land here in a later phase."
/>

<EmptyState
	icon={MessageSquareIcon}
	title="Chat is coming next"
	description="The shell is ready. Connect the SSE chat API in Phase 6."
/>
