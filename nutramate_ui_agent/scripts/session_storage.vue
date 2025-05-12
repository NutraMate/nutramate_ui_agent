<script>
	export default {
		created() {
			const initialValue = this.readSession();
			if (initialValue !== null) {
				this.value = initialValue;
				return
			}
			this.writeSession();
		},
		methods: {
			readSession() {
				return sessionStorage.getItem(this.key);
			},
			writeSession() {
				if (this.value === null) {
					sessionStorage.removeItem(this.key);
					return
				}

				sessionStorage.setItem(this.key, this.value);
			}
		},
    watch: {
      value() {
        this.writeSession();
      }
    }
	}
</script>
