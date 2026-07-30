import type { UserRole } from '$lib/types';

export type AppNavItem = {
	href: string;
	label: string;
	description: string;
	/** If true, item is shown only for admin/member. */
	requiresChat?: boolean;
};

export const appNavItems: AppNavItem[] = [
	{
		href: '/chat',
		label: 'Chat',
		description: 'Ask questions about indexed documents',
		requiresChat: true
	},
	{
		href: '/documents',
		label: 'Documents',
		description: 'Upload PDFs and track indexing status'
	},
	{
		href: '/search',
		label: 'Search',
		description: 'Inspect retrieved chunks and similarity scores'
	}
];

export function visibleNavItems(role: UserRole | null | undefined): AppNavItem[] {
	return appNavItems.filter((item) => {
		if (!item.requiresChat) return true;
		return role === 'admin' || role === 'member';
	});
}
