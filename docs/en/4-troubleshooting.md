[Português](../pt/4-solucao-de-problemas.md) | [Español](../es/4-solucion-de-problemas.md) | **English**

# 4. Troubleshooting

## On your computer

| Symptom | Likely cause | What to do |
|---|---|---|
| `Cannot connect to the Docker daemon` or `error during connect` | Docker Desktop is closed | Open it and wait for it to start |
| `port is already allocated` | Port 8000 is in use | Use `-p 8001:8000` and open `http://localhost:8001` |
| `failed to read dockerfile` | Terminal in the wrong folder | Go back to the `dmorh` folder |
| `denied: requested access to the resource is denied` on push | Not signed in, or wrong username in the image | Run `docker login` and check the name used in `-t` |
| `invalid reference format` | Uppercase letters in the image name, or a space in `YOUR_USER` | Use only lowercase letters, without spaces |
| `Chart.yaml file is missing` in Helm | Docker did not find the folder | Run it from `dmorh`, with `"${PWD}/chart:/chart"` in quotes |
| `parse` or `YAML` error in Helm | Spaces changed in `values.yaml` | Compare with the original: `git diff chart/demo-rh/values.yaml` |

## During the import

| Symptom | Likely cause | What to do |
|---|---|---|
| **Import Framework** does not appear | User without the administrator role | Ask the PCAI administrator for access |
| The chart version already exists | The same `version` was sent before | Increase `version` in `Chart.yaml` and generate another package |
| Error status, or never reaches **Ready** | Often, the image was not downloaded (`ImagePullBackOff`) | Check `image.repository` and `image.tag`, and whether the tag opens on Docker Hub in a private window |
| The image is correct but does not download | PCAI has no internet access, or Docker Hub limited the downloads | Talk to the administrator. The image can be kept in an internal registry; change `image.repository` |
| `exec format error` | Image built for another architecture | Repeat step 3 with `--platform linux/amd64` |

If the administrator has `kubectl`, these commands show the exact cause:

```
kubectl get pods -n demo-rh
```

```
kubectl describe pod -n demo-rh -l app.kubernetes.io/name=demo-rh
```

```
kubectl logs -n demo-rh -l app.kubernetes.io/name=demo-rh
```

## In the assistant

Open `https://demo-rh.<domain>/agente/status?testar=true` and read the `erro` field.

| Symptom | Likely cause | What to do |
|---|---|---|
| `url` is `null` | `llm.baseUrl` is empty | Fill it in under **Configure** |
| HTTP 401 or 403 | Token is wrong, expired or lacks permission | Ask for another token and change `llm.apiKey` |
| HTTP 404 | Wrong URL or model name | Check `llm.baseUrl` and `llm.model` |
| Certificate error | The pod does not trust the endpoint certificate | Set `tls.caConfigMap`. For a quick test, `tls.verify: false` |
| Timeout | Model is off or starting | Try again. If it continues, increase `llm.timeoutSeconds` |
| Slow answers | Model with reasoning turned on | Try `llm.thinking: "false"` |
| The assistant refuses a request about vacations | The model misclassified the request | Rephrase it with the employee's name or ID and complete dates |

## The bookings disappeared

Without `persistence.enabled`, the data returns to its initial state whenever the pod restarts, including after a **Configure**.
To keep it, use `persistence.enabled: true`.

## Image in a private repository

You need `kubectl` and a Docker Hub access token with read permission.

1. Create the credential in the application namespace. The namespace must exist.

```
kubectl create secret docker-registry dockerhub -n demo-rh --docker-server=https://index.docker.io/v1/ --docker-username=YOUR_USER --docker-password=DOCKER_HUB_TOKEN
```

2. Enter it in the chart values:

```yaml
imagePullSecrets:
  - name: dockerhub
```

---

Back to the [start](../../README.en.md).
