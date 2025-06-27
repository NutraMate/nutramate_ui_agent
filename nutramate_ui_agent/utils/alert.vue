<template>
  <div class="alert-container">
    <div
      v-for="(alert, index) in alerts"
      :key="index"
      :style="alertStyle(alert)"
      class="alert-box"
    >
      <div style="display: flex; align-items: center">
        <v-icon color="white" class="mr-2">
          {{ iconName(alert) }}
        </v-icon>
        <span :style="textStyle">{{ alert.text }}</span>
      </div>
      <v-btn icon color="white" @click="dismiss(index)">
        <v-icon>mdi-close-circle</v-icon>
      </v-btn>
    </div>
  </div>
</template>

<script>
export default {
	data() {
		return {
			alerts: [],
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
		textStyle() {
			return {
				fontWeight: "bold",
				fontSize: "1.2rem",
			};
		},
	},
	watch: {
		alerts(newAlerts, oldAlerts) {
			const oldLength = oldAlerts ?? 0;
			if (oldLength >= newAlerts.length) {
				return;
			}

			let delay;
			switch (newAlerts[newAlerts.length - 1].type) {
				case "success":
					delay = 3000;
					break;
				case "info":
					delay = 3000;
					break;
				case "warning":
					delay = 10000;
					break;
				case "error":
					delay = 10000;
					break;
				default:
					console.warning(
						`Unknown alert type: ${newAlerts[newAlerts.length - 1].type}`,
					);
					return;
			}

			setTimeout(() => {
				this.dismiss(newAlerts.length - 1);
			}, delay);
		},
	},
	methods: {
		dismiss(index) {
			// Python's callback
			this.on_close(index);
		},
		iconName(alert) {
			return this.iconNames[alert.type];
		},
		alertStyle(alert) {
			return {
				display: "flex",
				alignItems: "center",
				justifyContent: "space-between",
				minWidth: "25%",
				padding: "0.5rem",
				borderRadius: "0.2rem",
				boxShadow: "1px 1px 3px 0px rgba(0, 0, 0, 0.2)",
				color: "white",
				backgroundColor: this.backgroundColors[alert.type],
				border: `1px solid ${this.borderColors[alert.type]}`,
			};
		},
	},
};
</script>

<style scoped>
.alert-container {
  position: fixed;
  top: 0;
  right: 0;
  margin: 1rem;
  z-index: 1000;
}
.alert-box {
  animation: springIn 1s cubic-bezier(0.25, 0.46, 0.45, 0.94) both;
  margin-bottom: 0.5rem;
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
