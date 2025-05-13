<script>
  export default {
    async mounted() {
      if (!await this.isAvailable()) {
        this.on_error({status: 503, message: "Desktop client is not available."});
        return
      }

      let response;
      try {
        response = await fetch("http://localhost:8000/init", { method: "POST", signal: AbortSignal.timeout(5000) });
      } catch (e) {
        if (e.name === "TimeoutError") {
          this.on_error({status: 408, message: "Timed out while connecting to the desktop client."});
          return
        }
        this.on_error({status: 500, message: e.message});
        return
      }

      if (!response.ok) {
        this.on_error({status: response.status, message: response.statusText});
        return
      }

      const json = await response.json();
      const client_id = json["client_id"];

      if (client_id === undefined) {
        this.on_error({status: 501, message: "Missing 'client_id' from response of the desktop client."});
        return
      }
      this.set_client_id(client_id);
    },
    methods: {
      async isAvailable() {
        let response;
        try {
          response = await fetch("http://localhost:8000", { method: "HEAD", signal: AbortSignal.timeout(1000) });
        } catch (e) {
          console.log(e)
          return false;
        }
        return response.ok
      }
    }
  }
</script>
