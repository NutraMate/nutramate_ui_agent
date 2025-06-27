<template>
  <iframe id="viewer" :style="style"></iframe>
</template>

<script>
export default {
	data() {
		return {
			base64_data: null,
			style: "",
		};
	},
	watch: {
		base64_data(newValue) {
			if (newValue === null) {
				return;
			}
			this.updateViewer(newValue);
		},
	},
	mounted() {
		if (this.base64_data === null) {
			return;
		}
		this.updateViewer(this.base64_data);
	},
	methods: {
		updateViewer(data) {
			const byteArray = Uint8Array.from(atob(data), (c) => c.charCodeAt(0));
			const blob = new Blob([byteArray], { type: "application/pdf" });

			const viewer = document.querySelector("#viewer");
			const objectUrl = URL.createObjectURL(blob);

			viewer.setAttribute("src", `${objectUrl}#view=FitH`);
			viewer.onload = () => URL.revokeObjectURL(objectUrl);
		},
	},
};
</script>
