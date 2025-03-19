<template>
  <!-- <iframe :src="`data:application/pdf;base64,${base64_data}`" :style="style"></iframe> -->
   <!-- <object :data="`data:application/pdf;base64,${base64_data}`" type="application/pdf" :style="style"></object> -->
  <iframe id="viewer" :style="style"></iframe>
</template>

<script>
  export default {
    data() {
      return {
        base64_data: "",
        style: ""
      };
    },
    watch: {
      base64_data(newValue) {
        this.updateViewer(newValue);
      },
    },
    mounted() {
      this.updateViewer(this.base64_data);
    },
    methods: {
      updateViewer(data) {
        const byteArray = Uint8Array.from(atob(data), c => c.charCodeAt(0));
        const blob = new Blob([byteArray], { type: "application/pdf" });

        const viewer = document.querySelector("#viewer");
        const objectUrl = URL.createObjectURL(blob);

        viewer.setAttribute("src", objectUrl);
        viewer.onload = () => URL.revokeObjectURL(objectUrl);
      }
    }
  };
</script>
