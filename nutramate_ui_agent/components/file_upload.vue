<template>
  <div
    class="container"
    :style="isDragging && 'border-color: green'"
    @click="onClick"
    @dragenter="dragenter"
    @dragover="dragover"
    @dragleave="dragleave"
    @drop="drop"
    :class="{ progress: is_loading }"
  >
    <v-progress-circular
      v-if="is_loading === 'boolean' && is_loading"
      indeterminate
      rotate="270"
      :size="100"
      :width="15"
      :color="color"
    ></v-progress-circular>
    <v-progress-circular
      v-else-if="typeof is_loading === 'number'"
      :value="is_loading"
      rotate="270"
      :size="100"
      :width="15"
      :color="color"
    >
      {{ is_loading }}%
    </v-progress-circular>
    <div v-else class="input-container">
      <input
        type="file"
        multiple
        name="file"
        id="file-input"
        class="hidden-input"
        @change="onChange"
        ref="file"
        :accept="accept"
        :disabled="disabled"
      />
      <svg
        xmlns="http://www.w3.org/2000/svg"
        height="48px"
        viewBox="0 -960 960 960"
        width="48px"
        fill="#000000"
      >
        <path
          d="M440-160H260q-91 0-155.5-63T40-377q0-78 47-139t123-78q25-92 100-149t170-57q117 0 198.5 81.5T760-520q69 8 114.5 59.5T920-340q0 75-52.5 127.5T740-160H520v-286l64 62 56-56-160-160-160 160 56 56 64-62v286Z"
        />
      </svg>
      <label for="file-input" class="file-label">
        <p class="ma-0" v-if="isDragging">Release to drop files here</p>
        <div v-else>
          <p class="ma-0">Drop files here or click to upload</p>
          <p class="ma-0 file-type">Accepted file types: {{ accept }}</p>
        </div>
      </label>
    </div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      accept: "",
      color: "primary",
      disabled: false,
      isDragging: false,
      dragCounter: 0, // Used to prevent flickering
      is_loading: false,
    };
  },
  methods: {
    onClick() {
      this.$refs.file.click();
    },
    fileToBase64(file) {
      return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result.split(",")[1]); // Remove the mime type
        reader.onerror = (error) => reject(error);

        reader.readAsDataURL(file);
      });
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
    },
    dragover(e) {
      e.preventDefault();
    },
    dragenter() {
      this.dragCounter++;
      this.isDragging = true;
    },
    dragleave() {
      this.dragCounter--;
      if (this.dragCounter !== 0) {
        return;
      }
      this.isDragging = false;
    },
    drop(e) {
      e.preventDefault();
      this.dragCounter = 0;

      this.$refs.file.files = e.dataTransfer.files;
      this.onChange(e);

      this.isDragging = false;
    },
  },
};
</script>

<style scoped>
.container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  border: 2px dashed grey;
  border-radius: 0.2rem;
  cursor: pointer;
  background-color: transparent;
}

.progress {
  cursor: progress;
  font-size: 1.5rem;
  text-align: center;
  font-weight: bold;
}


.input-container {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.hidden-input {
  opacity: 0;
  overflow: hidden;
  position: absolute;
  width: 1px;
  height: 1px;
}

.file-label {
  font-size: 1.5rem;
  text-align: center;
  cursor: pointer;
}

.file-type {
  font-size: 1rem;
}
</style>
