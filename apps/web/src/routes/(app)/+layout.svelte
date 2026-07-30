<script lang="ts">
	import AppShell from '$lib/components/AppShell.svelte';

	let { children } = $props();
</script>

<!-- User email/role wired in Phase 3 auth -->
<AppShell email={null} role={null}>
	{@render children()}
</AppShell>
