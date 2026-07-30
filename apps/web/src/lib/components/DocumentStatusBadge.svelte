<script lang="ts">
	import { Badge } from '$lib/components/ui/badge/index.js';
	import type { DocumentStatus } from '$lib/types';
	import type { BadgeVariant } from '$lib/components/ui/badge/index.js';

	let { status }: { status: DocumentStatus } = $props();

	const variantByStatus: Record<DocumentStatus, BadgeVariant> = {
		pending: 'outline',
		processing: 'secondary',
		ready: 'default',
		failed: 'destructive'
	};
</script>

<Badge variant={variantByStatus[status]} class="capitalize">{status}</Badge>
