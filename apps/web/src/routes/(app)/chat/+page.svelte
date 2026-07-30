<script lang="ts">
	import { tick } from 'svelte';
	import MessageSquareIcon from '@lucide/svelte/icons/message-square';
	import SquareIcon from '@lucide/svelte/icons/square';
	import { ApiError } from '$lib/api/client';
	import { streamChat } from '$lib/api/chat';
	import { session } from '$lib/auth/session.svelte';
	import EmptyState from '$lib/components/EmptyState.svelte';
	import ErrorAlert from '$lib/components/ErrorAlert.svelte';
	import PageHeader from '$lib/components/PageHeader.svelte';
	import { Button } from '$lib/components/ui/button/index.js';
	import { Textarea } from '$lib/components/ui/textarea/index.js';
	import { canChat, type ChatMessage, type ChatStreamEvent, type UiChatMessage } from '$lib/types';

	let messages = $state<UiChatMessage[]>([]);
	let draft = $state('');
	let streaming = $state(false);
	let errorMessage = $state<string | null>(null);
	let feedEl: HTMLDivElement | null = $state(null);
	let abortController: AbortController | null = null;

	const allowed = $derived(canChat(session.user?.role));

	function newId(): string {
		return crypto.randomUUID();
	}

	async function scrollToBottom(): Promise<void> {
		await tick();
		if (feedEl) {
			feedEl.scrollTop = feedEl.scrollHeight;
		}
	}

	function updateAssistant(
		id: string,
		patch: Partial<UiChatMessage> | ((current: UiChatMessage) => UiChatMessage)
	): void {
		messages = messages.map((message) => {
			if (message.id !== id) return message;
			return typeof patch === 'function' ? patch(message) : { ...message, ...patch };
		});
	}

	function buildHistory(): ChatMessage[] {
		return messages.map((message) => ({
			role: message.role,
			content: message.content
		}));
	}

	function stopStreaming(): void {
		abortController?.abort();
		abortController = null;
	}

	async function sendMessage(): Promise<void> {
		if (!allowed || streaming) return;
		const text = draft.trim();
		if (!text) return;

		errorMessage = null;
		const history = buildHistory();
		const userMessage: UiChatMessage = {
			id: newId(),
			role: 'user',
			content: text,
			status: 'completed'
		};
		const assistantId = newId();
		const assistantMessage: UiChatMessage = {
			id: assistantId,
			role: 'assistant',
			content: '',
			status: 'streaming'
		};

		messages = [...messages, userMessage, assistantMessage];
		draft = '';
		streaming = true;
		abortController = new AbortController();
		await scrollToBottom();

		try {
			await streamChat(
				{ message: text, history },
				{
					signal: abortController.signal,
					onEvent: (event: ChatStreamEvent) => {
						if (event.type === 'token' && event.content) {
							updateAssistant(assistantId, (current) => ({
								...current,
								content: current.content + event.content
							}));
						} else if (event.type === 'error') {
							updateAssistant(assistantId, {
								status: 'error',
								error: event.content || 'Chat stream error'
							});
							errorMessage = event.content || 'Chat stream error';
						} else if (event.type === 'done') {
							updateAssistant(assistantId, (current) => ({
								...current,
								status: current.status === 'error' ? 'error' : 'completed'
							}));
						}
						void scrollToBottom();
					}
				}
			);

			updateAssistant(assistantId, (current) =>
				current.status === 'streaming' ? { ...current, status: 'completed' } : current
			);
		} catch (err) {
			if (err instanceof DOMException && err.name === 'AbortError') {
				updateAssistant(assistantId, (current) => ({
					...current,
					status: current.content ? 'completed' : 'error',
					error: current.content ? undefined : 'Generation stopped'
				}));
			} else if (err instanceof ApiError) {
				errorMessage = err.message;
				updateAssistant(assistantId, {
					status: 'error',
					error: err.message
				});
			} else if (err instanceof Error) {
				errorMessage = err.message;
				updateAssistant(assistantId, {
					status: 'error',
					error: err.message
				});
			} else {
				errorMessage = 'Chat failed';
				updateAssistant(assistantId, {
					status: 'error',
					error: 'Chat failed'
				});
			}
		} finally {
			streaming = false;
			abortController = null;
			await scrollToBottom();
		}
	}

	function onSubmit(event: Event): void {
		event.preventDefault();
		void sendMessage();
	}

	function onKeydown(event: KeyboardEvent): void {
		if (event.key === 'Enter' && !event.shiftKey) {
			event.preventDefault();
			void sendMessage();
		}
	}
</script>

<PageHeader
	title="Chat"
	description="Ask questions about indexed documents. Answers stream from the RAG pipeline."
/>

{#if !allowed}
	<EmptyState
		icon={MessageSquareIcon}
		title="Chat is not available"
		description="Your role is viewer. Chat requires admin or member permissions."
	/>
{:else}
	{#if errorMessage}
		<div class="mb-4">
			<ErrorAlert title="Chat error" message={errorMessage} />
		</div>
	{/if}

	<div
		class="border-border bg-card/40 flex min-h-[32rem] flex-col overflow-hidden rounded-xl border"
	>
		<div bind:this={feedEl} class="flex-1 space-y-4 overflow-y-auto px-4 py-4 sm:px-5">
			{#if messages.length === 0}
				<div class="text-muted-foreground flex h-full min-h-64 items-center justify-center text-sm">
					Ask a question about your documents to start.
				</div>
			{:else}
				{#each messages as message (message.id)}
					<div class="flex {message.role === 'user' ? 'justify-end' : 'justify-start'}">
						<div
							class="max-w-[min(100%,42rem)] space-y-3 rounded-2xl px-4 py-3 text-sm {message.role ===
							'user'
								? 'bg-primary text-primary-foreground'
								: 'bg-muted/70 text-foreground'}"
						>
							{#if message.content}
								<p class="whitespace-pre-wrap text-pretty">{message.content}</p>
							{:else if message.status === 'streaming'}
								<p class="text-muted-foreground animate-pulse">Thinking…</p>
							{/if}

							{#if message.status === 'error' && message.error}
								<p class="text-destructive text-xs">{message.error}</p>
							{/if}
						</div>
					</div>
				{/each}
			{/if}
		</div>

		<form class="border-border space-y-3 border-t p-4" onsubmit={onSubmit}>
			<Textarea
				rows={3}
				placeholder="Ask about your documents… (Enter to send, Shift+Enter for newline)"
				bind:value={draft}
				disabled={streaming}
				onkeydown={onKeydown}
			/>
			<div class="flex items-center justify-end gap-2">
				{#if streaming}
					<Button type="button" variant="outline" onclick={stopStreaming}>
						<SquareIcon class="size-3.5" aria-hidden="true" />
						Stop
					</Button>
				{/if}
				<Button type="submit" disabled={streaming || !draft.trim()}>
					{streaming ? 'Streaming…' : 'Send'}
				</Button>
			</div>
		</form>
	</div>
{/if}
