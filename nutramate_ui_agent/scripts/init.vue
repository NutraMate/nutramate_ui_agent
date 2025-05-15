<script>
  export default {
    async mounted() {
      if (!await this.isAvailable()) {
        const message = "Desktop client is not available.";
        this.on_error({status: 503, message});
        throw new Error(message);
      }

      let response;
      try {
        response = await fetch("http://localhost:8000/init", { method: "POST", signal: AbortSignal.timeout(5000) });
      } catch (e) {
        if (e.name === "TimeoutError") {
          const message = "Timed out while connecting to the desktop client.";
          this.on_error({status: 408, message});
          throw new Error(message);
        }
        this.on_error({status: 500, message: e.message});
        throw e;
      }

      if (!response.ok) {
        this.on_error({status: response.status, message: response.statusText});
        throw new Error(response.statusText);
      }

      const json = await response.json();
      const client_id = json["client_id"];

      if (client_id === undefined) {
        const message = "Missing 'client_id' from response of the desktop client.";
        this.on_error({status: 501, message});
        throw new Error(message);
      }
      this.set_client_id(client_id);
    },
    methods: {
      async isAvailable() {
        let response;
        try {
          response = await fetch("http://localhost:8000", { method: "HEAD", signal: AbortSignal.timeout(1000) });
        } catch (e) {
          console.error(e)
          return false;
        }
        return response.ok
      }
    }
  }
</script>
