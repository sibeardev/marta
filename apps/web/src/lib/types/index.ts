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
