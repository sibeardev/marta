export type UserRole = 'admin' | 'member' | 'viewer';

export type LoginRequest = {
	email: string;
	password: string;
};

export type TokenResponse = {
	access_token: string;
	token_type: string;
};

export type UserInfo = {
	id: string;
	email: string;
	role: UserRole;
};

export type DocumentStatus = 'pending' | 'processing' | 'ready' | 'failed';

export type DocumentResponse = {
	id: string;
	title: string;
	status: DocumentStatus;
	mime_type: string;
	created_at: string;
	error_message: string | null;
	task_id?: string | null;
};

export type ContextChunk = {
	text: string;
	document_id: string;
	document_title: string | null;
	page_number: number | null;
	chunk_index: number;
	score: number;
};

export type SearchRequest = {
	query: string;
	top_k?: number | null;
};

export type SearchResponse = {
	query: string;
	chunks: ContextChunk[];
};

export type ChatMessageRole = 'user' | 'assistant' | 'system';

export type ChatMessage = {
	role: ChatMessageRole;
	content: string;
};

export type ChatStreamEvent = {
	type: 'token' | 'citation' | 'done' | 'error';
	content: string | null;
	citations: ContextChunk[] | null;
};

export type UiChatMessage = {
	id: string;
	role: 'user' | 'assistant';
	content: string;
	status?: 'streaming' | 'completed' | 'error';
	error?: string;
};

export function canWriteDocuments(role: UserRole | null | undefined): boolean {
	return role === 'admin' || role === 'member';
}

export function canChat(role: UserRole | null | undefined): boolean {
	return role === 'admin' || role === 'member';
}

export function isTerminalDocumentStatus(status: DocumentStatus): boolean {
	return status === 'ready' || status === 'failed';
}
