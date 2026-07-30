<script lang="ts">
	import { goto } from '$app/navigation';
	import { onMount } from 'svelte';
	import AppShell from '$lib/components/AppShell.svelte';
	import LoadingState from '$lib/components/LoadingState.svelte';
	import { session } from '$lib/auth/session.svelte';

	let { children } = $props();
	let checking = $state(true);

	onMount(async () => {
		session.hydrate();
		if (!session.token) {
			await goto('/login');
			return;
		}
		await session.ensureUser();
		if (!session.token) {
			await goto('/login');
			return;
		}
		checking = false;
	});
</script>

{#if checking}
	<div class="flex min-h-screen items-center justify-center p-8">
		<div class="w-full max-w-sm">
			<LoadingState label="Checking session…" rows={4} />
		</div>
	</div>
{:else}
	<AppShell>
		{@render children()}
	</AppShell>
{/if}
