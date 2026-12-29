[Português](../pt/1-procedimento.md) | [Español](../es/1-procedimiento.md) | **English**

# 1. Complete procedure: from GitHub to PCAI

By the end, the demo will be running on your PCAI, with **your** image and **your** Helm package.

| Step | Where | Result |
|---|---|---|
| [1. Prepare your computer](#step-1-prepare-your-computer) | Your computer | Tools installed |
| [2. Download the project](#step-2-download-the-project) | Your computer | `dmorh` folder |
| [3. Build and test the image](#step-3-build-and-test-the-image) | Your computer | Demo open on `localhost` |
| [4. Publish the image](#step-4-publish-the-image-to-docker-hub) | Docker Hub | Image that PCAI can download |
| [5. Generate the Helm package](#step-5-generate-the-helm-package) | Your computer | `demo-rh-0.5.0.tgz` file |
| [6. Import into PCAI](#step-6-import-into-pcai) | PCAI | Application installed |
| [7. Check](#step-7-check-the-installation) | PCAI | LLM responding |
| [8. Change it later](#step-8-change-the-configuration-or-the-version) | PCAI | New LLM or new version |

**Three terms to begin with**

- **Image**: the application packaged with everything it needs to run. A **container** is a running image.
- **Helm chart**: the files that tell Kubernetes, the foundation of PCAI, how to run that image.
- **Helm package**: the chart compressed into a `.tgz`. This is the file you send to PCAI.

**How to read the commands**

- Run them in PowerShell (Windows) or in the terminal (Linux and macOS). They are the same in both, unless stated otherwise.
- Replace `YOUR_USER` with your Docker Hub username, in lowercase.

---

## Step 1: prepare your computer

| You need | Notes |
|---|---|
| [Git](https://git-scm.com/downloads) | To download the project |
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | It must be **open** during the procedure. On Linux, Docker Engine also works |
| [Docker Hub](https://hub.docker.com/) account | Free. Write down the username |
| PCAI **administrator** user | Only administrators can import frameworks |
| LLM URL and token | Ask whoever manages the models on your PCAI. The API must be OpenAI-compatible |

You do not need to install Python or Helm: both run inside containers. You do not need `kubectl` either.

Check that the tools respond:

```
git --version
```

```
docker version
```

The second command must show the **Client** and **Server** sections. If **Server** is missing, open Docker Desktop and wait for it to start.

## Step 2: download the project

```
git clone https://github.com/mrpaladini/dmorh.git
```

```
cd dmorh
```

All the following commands start from this folder, `dmorh`.

## Step 3: build and test the image

**3.1. Build the image.** The dot at the end is part of the command.

```
docker build --platform linux/amd64 -t YOUR_USER/demo-rh:1.4.0 .
```

- `--platform linux/amd64` builds the image for x86 servers. It is essential on Macs with an Apple chip.
- `-t` gives the image a name and a version: `user/name:version`. The version is called a **tag**.

The first time may take a few minutes, because it downloads Debian and Python.

**3.2. Run it on your computer.**

```
docker run --rm -p 8000:8000 YOUR_USER/demo-rh:1.4.0
```

When `Uvicorn running on http://0.0.0.0:8000` appears, open <http://localhost:8000>. You should see the list of employees.
If the screen appears in Portuguese, click the United States flag in the upper right corner.

![Manual panel](images/panel.png)

The assistant does not respond yet, because no LLM has been configured. To stop, go back to the terminal and press `Ctrl+C`.

**3.3. Optional: test with the LLM.** This only works if your computer can reach the LLM URL.

```
docker run --rm -p 8000:8000 -e LLM_BASE_URL=https://LLM-URL/v1 -e LLM_API_KEY=TOKEN YOUR_USER/demo-rh:1.4.0
```

Open <http://localhost:8000/agente/status?testar=true>. The response must contain `"ok":true`.

## Step 4: publish the image to Docker Hub

PCAI cannot see your computer. It downloads the image from a registry, which here is Docker Hub.

**4.1. Sign in to your account.**

```
docker login
```

Follow the on-screen instructions to confirm access in the browser.

**4.2. Push the image.**

```
docker push YOUR_USER/demo-rh:1.4.0
```

The `demo-rh` repository is created in your account on the first push.

**4.3. Check.** Open `https://hub.docker.com/r/YOUR_USER/demo-rh/tags` in a private browser window.
If the `1.4.0` tag appears, the image is public and PCAI can download it without a password.

> If your repository is private, see [Image in a private repository](4-troubleshooting.md#image-in-a-private-repository).

## Step 5: generate the Helm package

**5.1. Point the chart to your image.** Open `chart/demo-rh/values.yaml` in a text editor and change `repository`:

```yaml
image:
  repository: docker.io/YOUR_USER/demo-rh
  tag: "1.4.0"
```

Keep the spaces at the beginning of the lines: in YAML, they are part of the structure.

Leave `llm.baseUrl` and `llm.apiKey` **empty**. The token must not be stored inside the package, which other people may copy.
You will enter it in PCAI.

**5.2. Validate the chart.**

```
docker run --rm -v "${PWD}/chart:/chart" -w /chart alpine/helm:3.19.0 lint demo-rh
```

The expected result is `1 chart(s) linted, 0 chart(s) failed`. You can ignore the `icon is recommended` notice.

**5.3. Review what will be installed.** This command shows the final Kubernetes files, without installing anything:

```
docker run --rm -v "${PWD}/chart:/chart" -w /chart alpine/helm:3.19.0 template demo-rh demo-rh
```

Find the `image:` line and check that it contains your username.

**5.4. Generate the package.**

```
docker run --rm -v "${PWD}/chart:/chart" -w /chart alpine/helm:3.19.0 package demo-rh
```

The `demo-rh-0.5.0.tgz` file appears inside the `chart` folder. This is the file you will import.

> **Already have Helm installed?** Go to the `chart` folder and use `helm lint demo-rh`, `helm template demo-rh demo-rh` and `helm package demo-rh`.

## Step 6: import into PCAI

Sign in to PCAI (HPE AI Essentials) as an **administrator**.

1. In the left menu, open **Tools & Frameworks**.
2. In the upper right corner, click **Import Framework**.
3. Complete the import wizard, screen by screen:

| Screen | Field | What to enter |
|---|---|---|
| **Framework Details** | Framework Name | `demo-rh` |
| | Version | `0.5.0` |
| | Description | `HR demo with an AI assistant` |
| | Category | Any you prefer, such as **Data Science**. It is the section where the application will appear |
| | Framework Icon | Any small image, such as a PNG |
| **Framework Chart** | Helm Chart | **Upload New Chart** |
| | File | `chart/demo-rh-0.5.0.tgz`, generated in step 5 |
| | Namespace | `demo-rh` |
| | Release Name | `demo-rh` |
| | Wait and Debug | Select both: PCAI waits for the application to be ready and gives details about any errors |
| **Framework Values** | Helm Values (YAML) | The LLM configuration, as shown below |
| **Review** | | Check everything and click **Submit** |

On the **Framework Values** screen, fill in the `llm` section:

```yaml
llm:
  baseUrl: "https://LLM-URL/v1"
  apiKey: "TOKEN"
  model: ""
```

- With `model` empty, the application uses the first model the endpoint lists. If there is more than one, enter the exact name.
- Don't have the URL and token yet? Leave the fields empty and fill them in later, in [step 8](#step-8-change-the-configuration-or-the-version). The screens work; only the assistant will not respond.
- Do not change `${DOMAIN_NAME}`: PCAI replaces this text with the domain of the environment.

> The screen names follow the [HPE documentation](https://docs.ezmeral.hpe.com/unified-analytics/15/ManageClusters/importing-applications.html)
> and may vary slightly depending on the PCAI version.

## Step 7: check the installation

1. In **Tools & Frameworks**, find the **demo-rh** tile, labeled **Imported**. Wait for the **Ready** status.
2. Click **Open**. The address is `https://demo-rh.<your PCAI domain>`.
3. Test the LLM at `https://demo-rh.<your PCAI domain>/agente/status?testar=true`:

| Response | Meaning |
|---|---|
| `"ok":true` | The model responded. All set |
| `"ok":false` | The `erro` field gives the reason. See [troubleshooting](4-troubleshooting.md) |

4. Open **AI assistant** and ask: `What is the vacation balance of F0002?`

The [demo script](3-reference.md#suggested-script-for-the-presentation) has more questions.

## Step 8: change the configuration or the version

### Change the URL, token or model

1. In **Tools & Frameworks**, click the three dots on the **demo-rh** tile and then **Configure**.
2. Change the `llm` section and confirm with **Configure**.
3. Wait for the application to restart and repeat the test in step 7.

You do not need to generate the image or the package again.

> When the application restarts, bookings return to their initial state. To keep them, use `persistence.enabled: true`.
> See the [reference](3-reference.md#chart-values).

### Publish a code change

1. Change the files in `app/`.
2. Repeat steps 3 and 4 with a **new tag**, such as `1.4.1`. If you reuse a tag, PCAI may keep using the old image.
3. In PCAI, open **Configure**, change `image.tag` to `1.4.1` and confirm.

### Publish a chart change

1. Change the files in `chart/demo-rh/`.
2. In `chart/demo-rh/Chart.yaml`, increase `version`, for example to `0.5.1`. PCAI does not accept the same version twice.
3. Repeat step 5 to generate the new package.
4. In PCAI, open the three dots on the tile, choose **Update**, send the new `.tgz` with **Upload** and click **Upgrade**.

The update cannot be undone. Before you start, copy the values shown in **Configure**, so you can check afterwards that they were kept.

### Remove the application

In the three dots on the tile, choose **Delete**.

---

## Checklist

- [ ] `docker version` shows Client and Server
- [ ] The demo opened at `http://localhost:8000`
- [ ] The tag appears on Docker Hub in a private window
- [ ] `values.yaml` has my username in `image.repository`
- [ ] `llm.apiKey` is empty in the file
- [ ] `helm lint` ended with `0 chart(s) failed`
- [ ] The **demo-rh** tile is **Ready** in PCAI
- [ ] `/agente/status?testar=true` returned `"ok":true`

Next document: [2. How the Helm chart was built](2-how-the-chart-was-built.md).
