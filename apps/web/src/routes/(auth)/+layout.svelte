<script lang="ts">
	import { goto } from '$app/navigation';
	import { onMount } from 'svelte';
	import { session } from '$lib/auth/session.svelte';
	import { canChat } from '$lib/types';

	let { children } = $props();
	let ready = $state(false);

	onMount(async () => {
		session.hydrate();
		if (session.token) {
			await session.ensureUser();
			if (session.token) {
				await goto(canChat(session.user?.role) ? '/chat' : '/documents');
				return;
			}
		}
		ready = true;
	});
</script>

{#if ready}
	<div class="relative flex min-h-screen items-center justify-center px-4 py-10">
		<div
			class="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,oklch(0.96_0.025_200)_0%,transparent_50%),linear-gradient(180deg,oklch(0.985_0.01_200),oklch(0.97_0.01_80))]"
			aria-hidden="true"
		></div>
		<div class="relative w-full max-w-md">
			{@render children()}
		</div>
	</div>
{/if}
