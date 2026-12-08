FROM golang:1.24-bookworm AS builder
ARG MINIO_RELEASE=RELEASE.2025-10-15T17-29-55Z
ENV CGO_ENABLED=0
RUN go install -trimpath github.com/minio/minio@${MINIO_RELEASE}

FROM alpine:3.22
COPY --from=builder /go/bin/minio /usr/local/bin/minio
RUN adduser -D -u 10001 minio && mkdir /data && chown minio /data
USER minio
EXPOSE 9000 9001
ENTRYPOINT ["/usr/local/bin/minio"]
CMD ["server", "/data", "--console-address", ":9001"]
