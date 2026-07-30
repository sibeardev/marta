export type AppNavItem = {
	href: string;
	label: string;
	description: string;
};

export const appNavItems: AppNavItem[] = [
	{
		href: '/chat',
		label: 'Chat',
		description: 'Ask questions with citations from indexed documents'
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
