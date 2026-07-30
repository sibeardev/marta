<script lang="ts">
	let { children } = $props();
</script>

<div class="relative flex min-h-screen items-center justify-center px-4 py-10">
	<div
		class="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,oklch(0.96_0.025_200)_0%,transparent_50%),linear-gradient(180deg,oklch(0.985_0.01_200),oklch(0.97_0.01_80))]"
		aria-hidden="true"
	></div>
	<div class="relative w-full max-w-md">
		{@render children()}
	</div>
</div>
