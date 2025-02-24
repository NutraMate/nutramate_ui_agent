<template>
  <div v-if="state" :style="alertStyle" class="alert-box">
    <div style="display: flex; align-items: center">
      <v-icon color="white" class="mr-2">
        {{ alertIcon }}
      </v-icon>
      <span :style="textStyle">{{ state.text }}</span>
    </div>
    <v-btn icon color="white" @click="dismiss" class="ml-10">
      <v-icon>mdi-close-circle</v-icon>
    </v-btn>
  </div>
</template>

<script>
export default {
  data() {
    return {
      state: null,
      duration: null,
      backgroundColors: {
        success: "#4CAF50", // Lighter green
        info: "#2196F3", // Lighter blue
        warning: "#FF9800", // Lighter orange
        error: "#F44336", // Lighter red
      },
      borderColors: {
        success: "#2E7D32", // Darker green
        info: "#1976D2", // Darker blue
        warning: "#E65100", // Darker orange
        error: "#B00020", // Darker red
      },
      iconNames: {
        success: "mdi-check-circle",
        info: "mdi-information",
        warning: "mdi-alert",
        error: "mdi-minus-circle",
      },
    };
  },
  computed: {
    alertStyle() {
      return {
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          position: "fixed",
          top: "0",
          right: "0",
          margin: "1rem",
          zIndex: "1000",
          minWidth: "25%",
          padding: "0.5rem",
          borderRadius: "0.2rem",
          boxShadow: "1px 1px 3px 0px rgba(0, 0, 0, 0.2)",
          color: "white",
          backgroundColor: this.backgroundColors[this.state.type],
          border: `1px solid ${this.borderColors[this.state.type]}`,
        };
    },
    alertIcon() {
      return this.iconNames[this.state ? this.state.type : "error"];
    },
    textStyle() {
      return {
        fontWeight: "bold",
        fontSize: "1.2rem",
      };
    },
  },
  methods: {
    dismiss() {
      this.state = null;

      // Python's callback
      this.on_close();
    },
  },
  mounted() {
    if (!this.duration) {
      return;
    }
    setTimeout(() => {
      this.dismiss();
    }, this.duration);
  },
};
</script>

<style scoped>
.alert-box {
  animation: springIn 1s cubic-bezier(0.25, 0.46, 0.45, 0.94) both;
}

@keyframes springIn {
  0% {
    transform: translateX(100%);
    opacity: 0;
  }
  25% {
    opacity: 1;
  }
  50% {
    transform: translateX(-10px); /* Overshoot */
  }
  70% {
    transform: translateX(5px); /* Bounce back */
  }
  100% {
    transform: translateX(0);
  }
}
</style>
