import { createServer } from "node:http";
import next from "next";
import { Server } from "socket.io";

const dev = process.env.NODE_ENV !== "production";
const hostname = dev ? "localhost" : "0.0.0.0";
const port = 3000;
const app = next({ dev, hostname, port });
const handler = app.getRequestHandler();

const httpServer = createServer(handler);
export const io = new Server(httpServer);

app.prepare().then(() => {
  io.on("connection", (socket) => {
    console.log(`a user connected: ${socket.id}`);
  });

  httpServer.on("error", console.error).listen(port, () => {
    console.log(`> Ready on http://${hostname}:${port}`);
  });
});
