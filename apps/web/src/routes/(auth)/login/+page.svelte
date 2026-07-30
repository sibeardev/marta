<script lang="ts">
	import { resolve } from '$app/paths';
	import { Button } from '$lib/components/ui/button/index.js';
</script>

<div class="space-y-6 rounded-2xl border border-border/80 bg-card/80 p-8 shadow-sm backdrop-blur">
	<div class="space-y-2 text-center">
		<a href={resolve('/chat')} class="inline-flex items-center justify-center gap-2">
			<span
				class="flex size-9 items-center justify-center rounded-md bg-primary text-sm font-semibold text-primary-foreground"
			>
				M
			</span>
			<span class="text-xl font-semibold tracking-tight">Marta</span>
		</a>
		<p class="text-sm text-muted-foreground">Sign in to continue</p>
	</div>

	<div class="space-y-3">
		<div class="space-y-1.5">
			<label class="text-sm font-medium" for="email">Email</label>
			<input
				id="email"
				type="email"
				disabled
				placeholder="member@example.com"
				class="w-full rounded-md border border-input bg-muted/40 px-3 py-2 text-sm text-muted-foreground"
			/>
		</div>
		<div class="space-y-1.5">
			<label class="text-sm font-medium" for="password">Password</label>
			<input
				id="password"
				type="password"
				disabled
				placeholder="••••••••"
				class="w-full rounded-md border border-input bg-muted/40 px-3 py-2 text-sm text-muted-foreground"
			/>
		</div>
		<Button class="w-full" disabled>Sign in</Button>
	</div>

	<p class="text-center text-xs text-pretty text-muted-foreground">
		Auth wiring comes in Phase 3. For now, open the app shell via Chat.
	</p>

	<Button href={resolve('/chat')} variant="outline" class="w-full">Continue to app</Button>
</div>
