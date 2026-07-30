<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import FileTextIcon from '@lucide/svelte/icons/file-text';
	import RefreshCwIcon from '@lucide/svelte/icons/refresh-cw';
	import UploadIcon from '@lucide/svelte/icons/upload';
	import { ApiError } from '$lib/api/client';
	import { getDocument, listDocuments, reindexDocument, uploadDocument } from '$lib/api/documents';
	import { session } from '$lib/auth/session.svelte';
	import DocumentStatusBadge from '$lib/components/DocumentStatusBadge.svelte';
	import EmptyState from '$lib/components/EmptyState.svelte';
	import ErrorAlert from '$lib/components/ErrorAlert.svelte';
	import LoadingState from '$lib/components/LoadingState.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import { Button } from '$lib/components/ui/button/index.js';
	import {
		DOCUMENT_POLL_INTERVAL_MS,
		MAX_UPLOAD_SIZE_BYTES,
		MAX_UPLOAD_SIZE_MB
	} from '$lib/documents/constants';
	import { canWriteDocuments, isTerminalDocumentStatus, type DocumentResponse } from '$lib/types';

	let documents = $state<DocumentResponse[]>([]);
	let loading = $state(true);
	let uploading = $state(false);
	let reindexingId = $state<string | null>(null);
	let errorMessage = $state<string | null>(null);
	let dragOver = $state(false);
	let fileInput: HTMLInputElement | null = $state(null);

	const canWrite = $derived(canWriteDocuments(session.user?.role));
	const pollingIds = new Set<string>();
	const pollTimers = new Map<string, ReturnType<typeof setTimeout>>();
	let destroyed = false;

	const dateFormatter = new Intl.DateTimeFormat(undefined, {
		dateStyle: 'medium',
		timeStyle: 'short'
	});

	function formatCreatedAt(value: string): string {
		return dateFormatter.format(new Date(value));
	}

	function upsertDocument(doc: DocumentResponse): void {
		const index = documents.findIndex((item) => item.id === doc.id);
		if (index === -1) {
			documents = [doc, ...documents];
			return;
		}
		documents = documents.map((item, i) => (i === index ? doc : item));
	}

	function clearPoll(id: string): void {
		pollingIds.delete(id);
		const timer = pollTimers.get(id);
		if (timer !== undefined) {
			clearTimeout(timer);
			pollTimers.delete(id);
		}
	}

	function schedulePoll(id: string): void {
		if (destroyed || pollingIds.has(id)) return;
		pollingIds.add(id);

		const tick = async () => {
			if (destroyed) return;
			try {
				const doc = await getDocument(id);
				if (destroyed) return;
				upsertDocument(doc);
				if (isTerminalDocumentStatus(doc.status)) {
					clearPoll(id);
					return;
				}
			} catch (err) {
				if (destroyed) return;
				errorMessage = err instanceof ApiError ? err.message : 'Failed to refresh document status';
				clearPoll(id);
				return;
			}

			const timer = setTimeout(() => {
				pollTimers.delete(id);
				void tick();
			}, DOCUMENT_POLL_INTERVAL_MS);
			pollTimers.set(id, timer);
		};

		void tick();
	}

	function startPollingIfNeeded(doc: DocumentResponse): void {
		if (!isTerminalDocumentStatus(doc.status)) {
			schedulePoll(doc.id);
		}
	}

	async function loadDocuments(): Promise<void> {
		loading = true;
		errorMessage = null;
		try {
			const items = await listDocuments();
			documents = items;
			for (const doc of items) {
				startPollingIfNeeded(doc);
			}
		} catch (err) {
			errorMessage = err instanceof ApiError ? err.message : 'Failed to load documents';
		} finally {
			loading = false;
		}
	}

	function validateFile(file: File): string | null {
		const isPdf = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf');
		if (!isPdf) return 'Only PDF files are allowed';
		if (file.size > MAX_UPLOAD_SIZE_BYTES) {
			return `File is too large (max ${MAX_UPLOAD_SIZE_MB} MB)`;
		}
		return null;
	}

	async function handleFile(file: File | undefined): Promise<void> {
		if (!file || !canWrite) return;
		const validationError = validateFile(file);
		if (validationError) {
			errorMessage = validationError;
			return;
		}

		uploading = true;
		errorMessage = null;
		try {
			const doc = await uploadDocument(file);
			upsertDocument(doc);
			startPollingIfNeeded(doc);
		} catch (err) {
			errorMessage = err instanceof ApiError ? err.message : 'Upload failed';
		} finally {
			uploading = false;
			if (fileInput) fileInput.value = '';
		}
	}

	async function onReindex(id: string): Promise<void> {
		if (!canWrite) return;
		reindexingId = id;
		errorMessage = null;
		try {
			const doc = await reindexDocument(id);
			clearPoll(id);
			upsertDocument(doc);
			startPollingIfNeeded(doc);
		} catch (err) {
			errorMessage = err instanceof ApiError ? err.message : 'Reindex failed';
		} finally {
			reindexingId = null;
		}
	}

	function onDrop(event: DragEvent): void {
		event.preventDefault();
		dragOver = false;
		const file = event.dataTransfer?.files?.[0];
		void handleFile(file);
	}

	onMount(() => {
		void loadDocuments();
	});

	onDestroy(() => {
		destroyed = true;
		for (const id of [...pollingIds]) {
			clearPoll(id);
		}
	});
</script>

<PageHeader
	title="Documents"
	description="Upload PDFs and follow indexing status from pending to ready."
>
	{#snippet actions()}
		<Button variant="outline" disabled={uploading || loading} onclick={() => void loadDocuments()}>
			Refresh
		</Button>
	{/snippet}
</PageHeader>

{#if errorMessage}
	<div class="mb-6">
		<ErrorAlert title="Documents error" message={errorMessage} />
	</div>
{/if}

{#if canWrite}
	<div
		class="mb-8 rounded-xl border border-dashed border-border p-6 transition-colors {dragOver
			? 'border-primary bg-accent/40'
			: 'bg-card/40'}"
		role="region"
		aria-label="PDF upload"
		ondragenter={(e) => {
			e.preventDefault();
			dragOver = true;
		}}
		ondragover={(e) => {
			e.preventDefault();
			dragOver = true;
		}}
		ondragleave={() => {
			dragOver = false;
		}}
		ondrop={onDrop}
	>
		<div class="flex flex-col items-center gap-3 text-center sm:flex-row sm:text-left">
			<div
				class="flex size-11 shrink-0 items-center justify-center rounded-full bg-muted text-muted-foreground"
			>
				<UploadIcon class="size-5" aria-hidden="true" />
			</div>
			<div class="min-w-0 flex-1 space-y-1">
				<p class="font-medium">Upload a PDF</p>
				<p class="text-sm text-muted-foreground">
					Drag and drop or choose a file. Max {MAX_UPLOAD_SIZE_MB} MB.
				</p>
			</div>
			<div class="flex shrink-0 items-center gap-2">
				<input
					bind:this={fileInput}
					type="file"
					accept="application/pdf,.pdf"
					class="sr-only"
					disabled={uploading}
					onchange={(e) => {
						const input = e.currentTarget;
						void handleFile(input.files?.[0]);
					}}
				/>
				<Button disabled={uploading} onclick={() => fileInput?.click()}>
					{uploading ? 'Uploading…' : 'Choose PDF'}
				</Button>
			</div>
		</div>
	</div>
{:else}
	<p class="mb-8 text-sm text-muted-foreground">
		Your role is viewer — you can browse documents, but upload and reindex are disabled.
	</p>
{/if}

{#if loading}
	<LoadingState label="Loading documents…" rows={5} />
{:else if documents.length === 0}
	<EmptyState
		icon={FileTextIcon}
		title="No documents yet"
		description={canWrite
			? 'Upload a PDF to start the extract → chunk → embed pipeline.'
			: 'No documents have been indexed yet.'}
	/>
{:else}
	<ul class="divide-y divide-border overflow-hidden rounded-xl border border-border">
		{#each documents as doc (doc.id)}
			<li
				class="flex flex-col gap-3 bg-card/50 px-4 py-4 sm:flex-row sm:items-center sm:justify-between"
			>
				<div class="min-w-0 space-y-1">
					<div class="flex flex-wrap items-center gap-2">
						<p class="truncate font-medium">{doc.title}</p>
						<DocumentStatusBadge status={doc.status} />
					</div>
					<p class="text-xs text-muted-foreground">
						{formatCreatedAt(doc.created_at)}
						{#if !isTerminalDocumentStatus(doc.status)}
							· indexing…
						{/if}
					</p>
					{#if doc.error_message}
						<p class="text-sm text-pretty text-destructive">{doc.error_message}</p>
					{/if}
				</div>
				{#if canWrite}
					<Button
						variant="outline"
						size="sm"
						disabled={reindexingId === doc.id || uploading}
						onclick={() => void onReindex(doc.id)}
					>
						<RefreshCwIcon class="size-4" aria-hidden="true" />
						{reindexingId === doc.id ? 'Reindexing…' : 'Reindex'}
					</Button>
				{/if}
			</li>
		{/each}
	</ul>
{/if}
