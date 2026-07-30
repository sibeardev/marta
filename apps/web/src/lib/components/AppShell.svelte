<script lang="ts">
	import { resolve } from '$app/paths';
	import type { Snippet } from 'svelte';
	import MenuIcon from '@lucide/svelte/icons/menu';
	import { Button } from '$lib/components/ui/button/index.js';
	import { Separator } from '$lib/components/ui/separator/index.js';
	import { Badge } from '$lib/components/ui/badge/index.js';
	import * as Sheet from '$lib/components/ui/sheet/index.js';
	import AppNav from '$lib/components/AppNav.svelte';

	let {
		children,
		email = null,
		role = null
	}: {
		children: Snippet;
		email?: string | null;
		role?: string | null;
	} = $props();

	let mobileOpen = $state(false);
</script>

{#snippet brand()}
	<a href={resolve('/chat')} class="flex items-center gap-2 px-3 py-1">
		<span
			class="flex size-8 items-center justify-center rounded-md bg-primary text-sm font-semibold tracking-tight text-primary-foreground"
		>
			M
		</span>
		<span class="text-base font-semibold tracking-tight">Marta</span>
	</a>
{/snippet}

{#snippet userBlock()}
	<div class="space-y-3 px-3">
		{#if email}
			<div class="space-y-1">
				<p class="truncate text-sm font-medium">{email}</p>
				{#if role}
					<Badge variant="secondary" class="capitalize">{role}</Badge>
				{/if}
			</div>
		{:else}
			<p class="text-sm text-muted-foreground">Not signed in</p>
		{/if}
		<Button href={resolve('/login')} variant="outline" size="sm" class="w-full">
			{email ? 'Log out' : 'Sign in'}
		</Button>
	</div>
{/snippet}

<div class="flex min-h-screen bg-background">
	<aside
		class="hidden w-60 shrink-0 flex-col border-r border-sidebar-border bg-sidebar text-sidebar-foreground md:flex"
	>
		<div class="flex h-14 items-center px-2">
			{@render brand()}
		</div>
		<Separator />
		<div class="flex-1 px-2 py-4">
			<AppNav />
		</div>
		<div class="pb-4">
			<Separator class="mb-4" />
			{@render userBlock()}
		</div>
	</aside>

	<div class="flex min-w-0 flex-1 flex-col">
		<header
			class="sticky top-0 z-20 flex h-14 items-center gap-3 border-b border-border/80 bg-background/80 px-4 backdrop-blur supports-backdrop-filter:bg-background/70 md:hidden"
		>
			<Sheet.Root bind:open={mobileOpen}>
				<Button
					variant="outline"
					size="icon"
					aria-label="Open menu"
					onclick={() => (mobileOpen = true)}
				>
					<MenuIcon class="size-4" />
				</Button>
				<Sheet.Content
					side="left"
					class="flex h-full w-72 flex-col bg-sidebar p-0 text-sidebar-foreground"
				>
					<div class="flex h-14 items-center px-2">
						{@render brand()}
					</div>
					<Separator />
					<div class="px-2 py-4">
						<AppNav onNavigate={() => (mobileOpen = false)} />
					</div>
					<div class="mt-auto pb-4">
						<Separator class="mb-4" />
						{@render userBlock()}
					</div>
				</Sheet.Content>
			</Sheet.Root>
			<span class="font-semibold tracking-tight">Marta</span>
		</header>

		<main class="relative flex-1">
			<div
				class="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,oklch(0.97_0.02_200)_0%,transparent_55%)]"
				aria-hidden="true"
			></div>
			<div class="relative mx-auto w-full max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
				{@render children()}
			</div>
		</main>
	</div>
</div>
