# HandAI distcc worker

The container uses the exact Buildroot-generated cross toolchain mounted
read-only at its original absolute path. This keeps Buildroot's compiler
wrapper and GCC helper paths valid inside the worker.

The worker listens on TCP port 3632 and accepts clients only from the local
`192.168.178.0/24` network.
