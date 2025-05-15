<script>
  export default {
    async mounted() {
      await this.update();
    },
    watch: {
      async key() {
        await this.update();
      },
      async value() {
        await this.update();
      },
      async expires() {
        await this.update();
      },
      async secure() {
        await this.update();
      },
      async samesite() {
        await this.update();
      },
      async secret() {
        await this.update();
      }
    },
    methods: {
      async update() {
        const response = await fetch("/api/httponly-cookie", { 
          method: "POST",
            headers: {
              "Content-Type": "application/json"
            },
          body: JSON.stringify({
            key: this.key,
            value: this.value,
            expires: this.expires,
            secure: this.secure,
            samesite: this.samesite,
            secret: this.secret,
          })
        });
        if (!response.ok) {
          throw new Error(await response.text());
        }
      }
    }
  }
</script>
