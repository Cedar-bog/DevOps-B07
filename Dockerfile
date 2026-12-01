FROM gcc:13-bookworm
WORKDIR /app
COPY . .
RUN make clean && make app && make verify
ENTRYPOINT ["/app/app"]
CMD ["4"]
