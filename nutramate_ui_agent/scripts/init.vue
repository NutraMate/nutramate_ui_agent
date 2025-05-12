<script>
  export default {
    async mounted() {
      const response = await fetch("http://localhost:8000/init", { method: "POST", signal: AbortSignal.timeout(5000) });
      if (!response.ok) {
        this.on_error(await response.text());
        return
      }

      const json = await response.json();
      const client_id = json["client_id"];

      if (client_id === undefined) {
        this.on_error("Missing 'client_id' from response of the desktop client.");
        return
      }
      this.set_client_id(client_id);
    }
  }
</script>
