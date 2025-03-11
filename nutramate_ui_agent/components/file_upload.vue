<template>
  <div>
    <input
      class="hidden-input"
      type="file"
      :multiple="multiple"
      name="file"
      id="file-input"
      @change="onChange"
      ref="file"
      :accept="accept"
    />
    <div v-for="(element, index) in children" :key="index" @click="onClick">
      <jupyter-widget :widget="element"></jupyter-widget>
    </div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      accept: "",
      color: "primary",
      multiple: true,
      style: ""
    };
  },
  methods: {
    fileToBase64(file) {
      return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result.split(",")[1]); // Remove the mime type
        reader.onerror = (error) => reject(error);

        reader.readAsDataURL(file);
      });
    },
    onClick() {
      this.$refs.file.click();
    },
    async onChange() {
      const files = [];
      for (const file of this.$refs.file.files) {
        files.push({
          name: file.name,
          size: file.size,
          data: await this.fileToBase64(file),
          type: file.type,
        });
      }

      // Call python's event_on_change function
      this.on_change(files);
    }
  },
};
</script>

<style scoped>
  .hidden-input {
    opacity: 0;
    overflow: hidden;
    position: absolute;
    width: 1px;
    height: 1px;
  }
</style>
