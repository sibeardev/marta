<script lang="ts">
	import { page } from '$app/state';
	import type { Component } from 'svelte';
	import FileTextIcon from '@lucide/svelte/icons/file-text';
	import MessageSquareIcon from '@lucide/svelte/icons/message-square';
	import SearchIcon from '@lucide/svelte/icons/search';
	import { session } from '$lib/auth/session.svelte';
	import { visibleNavItems } from '$lib/navigation';
	import { cn } from '$lib/utils.js';

	const icons: Record<string, Component> = {
		'/chat': MessageSquareIcon,
		'/documents': FileTextIcon,
		'/search': SearchIcon
	};

	let {
		onNavigate
	}: {
		onNavigate?: () => void;
	} = $props();

	const items = $derived(visibleNavItems(session.user?.role));

	function isActive(href: string): boolean {
		return page.url.pathname === href || page.url.pathname.startsWith(`${href}/`);
	}
</script>

<nav class="flex flex-col gap-1" aria-label="Main">
	{#each items as item (item.href)}
		{@const Icon = icons[item.href]}
		{@const active = isActive(item.href)}
		<a
			href={item.href}
			onclick={() => onNavigate?.()}
			class={cn(
				'flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors',
				active
					? 'bg-sidebar-accent font-medium text-sidebar-accent-foreground'
					: 'text-sidebar-foreground/80 hover:bg-sidebar-accent/70 hover:text-sidebar-accent-foreground'
			)}
			aria-current={active ? 'page' : undefined}
		>
			{#if Icon}
				<Icon class="size-4 shrink-0" aria-hidden="true" />
			{/if}
			<span>{item.label}</span>
		</a>
	{/each}
</nav>
