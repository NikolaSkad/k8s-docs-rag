# Sources

The text comes from the official Kubernetes documentation, https://github.com/kubernetes/website

- Commit: `d30121430c3031305838af148e6ee6e975d8d32d`
- License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Copyright: The Kubernetes Authors
- Changes: Hugo shortcodes, comments and link targets are removed, then the text is split into chunks

The files are downloaded by `python -m rag.ingest` and are not stored in this repo. The app reads the commit and the list below.

## Pages

- `concepts/overview/_index.md`
- `concepts/overview/components.md`
- `concepts/overview/working-with-objects/labels.md`
- `concepts/overview/working-with-objects/annotations.md`
- `concepts/overview/working-with-objects/namespaces.md`
- `concepts/overview/working-with-objects/names.md`
- `concepts/architecture/nodes.md`
- `concepts/architecture/controller.md`
- `concepts/architecture/garbage-collection.md`
- `concepts/workloads/pods/_index.md`
- `concepts/workloads/pods/pod-lifecycle.md`
- `concepts/workloads/pods/pod-termination.md`
- `concepts/workloads/pods/probes.md`
- `concepts/workloads/pods/init-containers.md`
- `concepts/workloads/pods/sidecar-containers.md`
- `concepts/workloads/pods/ephemeral-containers.md`
- `concepts/workloads/pods/disruptions.md`
- `concepts/workloads/pods/pod-qos.md`
- `concepts/workloads/controllers/deployment.md`
- `concepts/workloads/controllers/replicaset.md`
- `concepts/workloads/controllers/statefulset.md`
- `concepts/workloads/controllers/daemonset.md`
- `concepts/workloads/controllers/job.md`
- `concepts/workloads/controllers/cron-jobs.md`
- `concepts/workloads/controllers/ttlafterfinished.md`
- `concepts/workloads/autoscaling/horizontal-pod-autoscale.md`
- `concepts/services-networking/service.md`
- `concepts/services-networking/ingress.md`
- `concepts/services-networking/dns-pod-service.md`
- `concepts/services-networking/network-policies.md`
- `concepts/services-networking/endpoint-slices.md`
- `concepts/configuration/configmap.md`
- `concepts/configuration/secret.md`
- `concepts/configuration/manage-resources-containers.md`
- `concepts/storage/volumes.md`
- `concepts/storage/persistent-volumes.md`
- `concepts/storage/storage-classes.md`
- `concepts/scheduling-eviction/assign-pod-node.md`
- `concepts/scheduling-eviction/taint-and-toleration.md`
- `concepts/scheduling-eviction/pod-priority-preemption.md`
- `concepts/scheduling-eviction/node-pressure-eviction.md`
- `concepts/policy/resource-quotas.md`
- `tasks/configure-pod-container/configure-liveness-readiness-startup-probes.md`
- `tasks/run-application/configure-pdb.md`
- `tasks/debug/debug-application/debug-pods.md`
