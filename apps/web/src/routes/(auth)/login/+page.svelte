<script lang="ts">
	import { goto } from '$app/navigation';
	import { ApiError } from '$lib/api/client';
	import { session } from '$lib/auth/session.svelte';
	import ErrorAlert from '$lib/components/ErrorAlert.svelte';
	import { Button } from '$lib/components/ui/button/index.js';
	import { Input } from '$lib/components/ui/input/index.js';
	import { Label } from '$lib/components/ui/label/index.js';

	let email = $state('user@example.com');
	let password = $state('********');
	let submitting = $state(false);
	let errorMessage = $state<string | null>(null);

	async function onSubmit(event: Event) {
		event.preventDefault();
		errorMessage = null;
		submitting = true;
		try {
			await session.login(email.trim(), password);
			await goto('/chat');
		} catch (err) {
			if (err instanceof ApiError) {
				errorMessage = err.message;
			} else if (err instanceof Error) {
				errorMessage = err.message;
			} else {
				errorMessage = 'Login failed';
			}
		} finally {
			submitting = false;
		}
	}
</script>

<div class="space-y-6 rounded-2xl border border-border/80 bg-card/80 p-8 shadow-sm backdrop-blur">
	<div class="space-y-2 text-center">
		<div class="inline-flex items-center justify-center gap-2">
			<span
				class="flex size-9 items-center justify-center rounded-md bg-primary text-sm font-semibold text-primary-foreground"
			>
				M
			</span>
			<span class="text-xl font-semibold tracking-tight">Marta</span>
		</div>
		<p class="text-sm text-muted-foreground">Sign in to continue</p>
	</div>

	{#if errorMessage}
		<ErrorAlert title="Sign in failed" message={errorMessage} />
	{/if}

	<form class="space-y-4" onsubmit={onSubmit}>
		<div class="space-y-1.5">
			<Label for="email">Email</Label>
			<Input
				id="email"
				type="email"
				autocomplete="username"
				required
				bind:value={email}
				disabled={submitting}
			/>
		</div>
		<div class="space-y-1.5">
			<Label for="password">Password</Label>
			<Input
				id="password"
				type="password"
				autocomplete="current-password"
				required
				bind:value={password}
				disabled={submitting}
			/>
		</div>
		<Button type="submit" class="w-full" disabled={submitting}>
			{submitting ? 'Signing in…' : 'Sign in'}
		</Button>
	</form>
</div>
