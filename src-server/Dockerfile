# Stage 1: Build
FROM node:24-alpine AS builder

# Set working directory
WORKDIR /app

# Copy package files and install dependencies
COPY package*.json ./
RUN npm install

# Copy the rest of the app source
COPY . .

# Build the NestJS app
RUN npm run build

# Stage 2: Run
FROM node:24-alpine

WORKDIR /app

# Copy only what's needed to run
COPY --from=builder /app/package*.json ./
COPY --from=builder /app/dist ./dist
COPY --from=builder /app/.env ./

RUN npm install --omit=dev --ignore-scripts

# Expose app port (default NestJS port)
EXPOSE 3000

ENV NODE_ENV=production

# Run the application
CMD ["npm", "run", "start:prod"]
