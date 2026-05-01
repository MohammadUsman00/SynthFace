import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { AudioUpload } from "@/components/AudioUpload";
import { BackgroundControl } from "@/components/BackgroundControl";
import { EmotionControl } from "@/components/EmotionControl";
import { ExportPanel } from "@/components/ExportPanel";
import { HeadPoseSliders } from "@/components/HeadPoseSliders";
import { HeroWave } from "@/components/HeroWave";
import { ModelSelector } from "@/components/ModelSelector";
import { PhotoUpload } from "@/components/PhotoUpload";
import { ProcessingProgress } from "@/components/ProcessingProgress";
import { Timeline } from "@/components/Timeline";
import { VideoPreview } from "@/components/VideoPreview";
import { useGeneration } from "@/hooks/useGeneration";
import { useSynthFaceStore } from "@/store/useSynthFaceStore";

const GITHUB_HREF = import.meta.env.VITE_GITHUB_URL ?? "https://github.com";

export default function App() {
  const { generate } = useGeneration();
  const est = useSynthFaceStore((s) => s.estSeconds);
  const jobStatus = useSynthFaceStore((s) => s.jobStatus);
  const [toast, setToast] = useState<{ msg: string; err?: boolean } | null>(null);
  const [cudaReady, setCudaReady] = useState<boolean | null>(null);

  useEffect(() => {
    void api.get<{ cuda_available?: boolean }>("/api/config").then(({ data }) => {
      setCudaReady(Boolean(data.cuda_available));
    });
  }, []);

  useEffect(() => {
    const navLinks = document.querySelectorAll<HTMLAnchorElement>(".nav-link");
    const sections = document.querySelectorAll("section[id]");
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            navLinks.forEach((l) => {
              l.style.color = "";
            });
            const active = document.querySelector(
              `.nav-link[href="#${entry.target.id}"]`,
            ) as HTMLElement | null;
            if (active) active.style.color = "var(--accent2)";
          }
        });
      },
      { threshold: 0.4 },
    );
    sections.forEach((s) => observer.observe(s));
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 4500);
    return () => clearTimeout(t);
  }, [toast]);

  const onGenerate = async () => {
    try {
      await generate();
      setToast({ msg: "Job started" });
    } catch (e) {
      setToast({ msg: e instanceof Error ? e.message : "Failed", err: true });
    }
  };

  return (
    <>
      <div className="blob blob-1" />
      <div className="blob blob-2" />
      <div className="blob blob-3" />

      <nav>
        <div className="nav-logo">
          <div className="nav-logo-icon">🎭</div>
          SynthFace
        </div>
        <div className="nav-links">
          <a className="nav-link" href="#studio">
            Studio
          </a>
          <a className="nav-link" href="#features">
            Features
          </a>
          <a className="nav-link" href="#pipeline">
            Pipeline
          </a>
          <a className="nav-link" href="#specs">
            Specs
          </a>
        </div>
        <div className="nav-badge">
          GPU · {cudaReady === null ? "…" : cudaReady ? "CUDA Ready" : "CPU"}
        </div>
      </nav>

      <section id="hero">
        <div className="container">
          <div className="hero-inner">
            <div className="hero-left">
              <div className="hero-tag">⚡ 100% Local · No API · Open Source</div>
              <h1 className="hero-title">
                Turn Any Photo
                <br />
                Into a <span>Talking Head</span>
                <br />
                Video
              </h1>
              <p className="hero-desc">
                Upload a single portrait photo and any audio clip. SynthFace uses First Order Motion Model + Wav2Lip to
                generate photorealistic talking head videos entirely on your machine — no cloud, no subscriptions.
              </p>
              <div className="hero-actions">
                <button
                  type="button"
                  className="btn-primary"
                  onClick={() =>
                    document.getElementById("studio")?.scrollIntoView({ behavior: "smooth" })
                  }
                >
                  Open Studio →
                </button>
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => window.open(GITHUB_HREF, "_blank", "noopener,noreferrer")}
                >
                  View on GitHub
                </button>
              </div>
              <div className="hero-stats">
                <div className="hero-stat">
                  <div className="hero-stat-val">3</div>
                  <div className="hero-stat-lbl">DL Models</div>
                </div>
                <div className="hero-stat">
                  <div className="hero-stat-val">1080p</div>
                  <div className="hero-stat-lbl">Max Output</div>
                </div>
                <div className="hero-stat">
                  <div className="hero-stat-val">6</div>
                  <div className="hero-stat-lbl">Emotions</div>
                </div>
                <div className="hero-stat">
                  <div className="hero-stat-val">0$</div>
                  <div className="hero-stat-lbl">API Cost</div>
                </div>
              </div>
            </div>
            <div className="hero-visual">
              <div className="hero-badge hero-badge-1">FOMM + Wav2Lip</div>
              <div className="hero-card">
                <div className="hero-card-header">
                  <div className="hch-dots">
                    <div className="hch-dot" style={{ background: "#ff5f57" }} />
                    <div className="hch-dot" style={{ background: "#febc2e" }} />
                    <div className="hch-dot" style={{ background: "#28c840" }} />
                  </div>
                  <span className="hch-title">synthface — studio.py</span>
                </div>
                <div className="hero-card-body">
                  <div className="video-preview-box">
                    <div className="vpb-ring" />
                    <div className="vpb-ring" />
                    <div className="vpb-ring" />
                    <div className="vpb-face">👤</div>
                    <div className="vpb-status">GENERATING</div>
                    <HeroWave />
                  </div>
                  <div className="gen-stages">
                    <div className="gen-stage">
                      <div className="gs-icon done">✓</div>
                      <span className="gs-label done">Face landmark detection</span>
                      <div className="gs-bar">
                        <div className="gs-fill done" />
                      </div>
                    </div>
                    <div className="gen-stage">
                      <div className="gs-icon done">✓</div>
                      <span className="gs-label done">FOMM motion synthesis</span>
                      <div className="gs-bar">
                        <div className="gs-fill done" />
                      </div>
                    </div>
                    <div className="gen-stage">
                      <div className="gs-icon active">⟳</div>
                      <span className="gs-label active">Wav2Lip sync rendering</span>
                      <div className="gs-bar">
                        <div className="gs-fill active" />
                      </div>
                    </div>
                    <div className="gen-stage">
                      <div className="gs-icon wait">○</div>
                      <span className="gs-label wait">Video composition</span>
                      <div className="gs-bar">
                        <div className="gs-fill wait" />
                      </div>
                    </div>
                  </div>
                </div>
              </div>
              <div className="hero-badge hero-badge-2">Sync Score: 94.2%</div>
            </div>
          </div>
        </div>
      </section>

      <div className="sep-line" />

      <section id="studio">
        <div className="container">
          <div className="section-header">
            <span className="section-eyebrow">// Main Interface</span>
            <h2 className="section-title">Generation Studio</h2>
            <p className="section-desc">Everything you need to synthesize, control, and export your talking head video.</p>
          </div>

          <div className="studio-layout">
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div className="panel-card">
                <div className="panel-header">
                  <div className="ph-title">
                    <span className="ph-icon">🖼</span> Source Photo
                  </div>
                  <span className="ph-badge">Step 1</span>
                </div>
                <div className="panel-body">
                  <PhotoUpload />
                </div>
              </div>

              <div className="panel-card">
                <div className="panel-header">
                  <div className="ph-title">
                    <span className="ph-icon">🎙</span> Audio Input
                  </div>
                  <span className="ph-badge">Step 2</span>
                </div>
                <div className="panel-body">
                  <AudioUpload />
                </div>
              </div>
            </div>

            <div className="center-panel">
              <VideoPreview />
              <Timeline />
            </div>

            <div className="right-panel">
              <div className="panel-card">
                <div className="panel-header">
                  <div className="ph-title">
                    <span className="ph-icon">🎭</span> Emotion
                  </div>
                </div>
                <div className="panel-body">
                  <EmotionControl />
                </div>
              </div>

              <div className="panel-card">
                <div className="panel-header">
                  <div className="ph-title">
                    <span className="ph-icon">🔄</span> Head Pose
                  </div>
                </div>
                <div className="panel-body">
                  <HeadPoseSliders />
                </div>
              </div>

              <div className="panel-card">
                <div className="panel-header">
                  <div className="ph-title">
                    <span className="ph-icon">🖼</span> Background
                  </div>
                </div>
                <div className="panel-body">
                  <BackgroundControl />
                </div>
              </div>

              <div className="panel-card">
                <div className="panel-header">
                  <div className="ph-title">
                    <span className="ph-icon">🤖</span> Model
                  </div>
                </div>
                <div className="panel-body">
                  <ModelSelector />
                </div>
              </div>

              <div className="panel-card export-card">
                <div className="panel-header">
                  <div className="ph-title">
                    <span className="ph-icon">📤</span> Export
                  </div>
                </div>
                <ExportPanel />
              </div>

              <div className="stats-row">
                <div className="stat-chip">
                  <div className="sc-val" id="estGenTime">
                    {est != null ? `~${est}s` : "—"}
                  </div>
                  <div className="sc-lbl">est. gen time</div>
                  <div className="sc-trend" id="estGenTrend" />
                </div>
                <div className="stat-chip">
                  <div className="sc-val" id="syncScoreVal">
                    —
                  </div>
                  <div className="sc-lbl">sync score</div>
                  <div className="sc-trend" id="syncScoreTrend" />
                </div>
              </div>

              <div className="panel-card">
                <div className="panel-header">
                  <div className="ph-title">Pipeline Progress</div>
                </div>
                <div className="panel-body">
                  <ProcessingProgress />
                </div>
              </div>

              <button
                type="button"
                className="generate-btn"
                id="generateBtn"
                onClick={() => void onGenerate()}
                disabled={jobStatus === "queued" || jobStatus === "running"}
              >
                {jobStatus === "queued" || jobStatus === "running" ? "⏳ Generating..." : "⚡ Generate Video"}
              </button>
            </div>
          </div>
        </div>
      </section>

      <div className="sep-line" style={{ marginTop: 80 }} />

      <section id="features">
        <div className="container">
          <div className="section-header">
            <span className="section-eyebrow">// Capabilities</span>
            <h2 className="section-title">Everything Built In</h2>
            <p className="section-desc">A complete local pipeline — no internet required after setup.</p>
          </div>
          <div className="features-grid">
            <div className="feature-card">
              <div className="fc-icon purple">🎯</div>
              <div className="fc-title">68-Point Face Mesh</div>
              <div className="fc-desc">
                MediaPipe face landmark detection with full mesh overlay. Auto-aligns and crops the face region for optimal
                model input.
              </div>
            </div>
            <div className="feature-card">
              <div className="fc-icon cyan">🔊</div>
              <div className="fc-title">Wav2Lip Sync</div>
              <div className="fc-desc">
                State-of-the-art lip synchronization using the Wav2Lip GAN model. Achieves up to 94% lip-sync accuracy on
                diverse audio.
              </div>
            </div>
            <div className="feature-card">
              <div className="fc-icon green">🎭</div>
              <div className="fc-title">Emotion Control</div>
              <div className="fc-desc">
                6 emotion presets injected as latent vectors into FOMM&apos;s keypoint predictor: neutral, happy, sad,
                surprised, angry, fearful.
              </div>
            </div>
            <div className="feature-card">
              <div className="fc-icon amber">🔄</div>
              <div className="fc-title">Head Pose Warping</div>
              <div className="fc-desc">
                Fine-grained control over yaw, pitch, and roll with direct keypoint manipulation. Natural-looking head
                motion at any angle.
              </div>
            </div>
            <div className="feature-card">
              <div className="fc-icon pink">🖼</div>
              <div className="fc-title">Background Replacement</div>
              <div className="fc-desc">
                Powered by U2Net (rembg) for clean background segmentation. Remove, blur, or replace with any custom image
                or video.
              </div>
            </div>
            <div className="feature-card">
              <div className="fc-icon red">📤</div>
              <div className="fc-title">Flexible Export</div>
              <div className="fc-desc">
                Export to MP4 (H.264), WEBM (VP9), or GIF at 480p/720p/1080p, from 12 to 60fps. FFmpeg handles all encoding
                locally.
              </div>
            </div>
          </div>
        </div>
      </section>

      <div className="sep-line" />

      <section id="pipeline">
        <div className="container">
          <div className="section-header">
            <span className="section-eyebrow">// Architecture</span>
            <h2 className="section-title">6-Stage Pipeline</h2>
            <p className="section-desc">Every stage is modular, inspectable, and replaceable.</p>
          </div>
          <div className="pipeline-steps">
            <div className="pipeline-step">
              <div className="ps-num">
                01
                <div className="ps-step-icon" style={{ background: "rgba(52,211,153,0.15)", color: "var(--green)" }}>
                  ✓
                </div>
              </div>
              <div className="ps-step-name">Face Detect</div>
              <div className="ps-step-sub">MediaPipe · dlib</div>
            </div>
            <div className="pipeline-step">
              <div className="ps-num">
                02
                <div
                  className="ps-step-icon"
                  style={{ background: "rgba(108,99,255,0.15)", color: "var(--accent2)" }}
                >
                  ⚙
                </div>
              </div>
              <div className="ps-step-name">FOMM Motion</div>
              <div className="ps-step-sub">Keypoint synthesis</div>
            </div>
            <div className="pipeline-step">
              <div className="ps-num">
                03
                <div
                  className="ps-step-icon"
                  style={{ background: "rgba(56,189,248,0.15)", color: "var(--accent3)" }}
                >
                  🔊
                </div>
              </div>
              <div className="ps-step-name">Wav2Lip</div>
              <div className="ps-step-sub">Lip sync GAN</div>
            </div>
            <div className="pipeline-step">
              <div className="ps-num">
                04
                <div className="ps-step-icon" style={{ background: "rgba(251,191,36,0.15)", color: "var(--amber)" }}>
                  🎭
                </div>
              </div>
              <div className="ps-step-name">Emotion Inject</div>
              <div className="ps-step-sub">Latent vector warp</div>
            </div>
            <div className="pipeline-step">
              <div className="ps-num">
                05
                <div className="ps-step-icon" style={{ background: "rgba(244,114,182,0.15)", color: "var(--pink)" }}>
                  🖼
                </div>
              </div>
              <div className="ps-step-name">BG Removal</div>
              <div className="ps-step-sub">rembg · U2Net</div>
            </div>
            <div className="pipeline-step">
              <div className="ps-num">
                06
                <div className="ps-step-icon" style={{ background: "rgba(248,113,113,0.15)", color: "var(--red)" }}>
                  📦
                </div>
              </div>
              <div className="ps-step-name">FFmpeg Export</div>
              <div className="ps-step-sub">H.264 / VP9 / GIF</div>
            </div>
          </div>
        </div>
      </section>

      <div className="sep-line" />

      <section id="specs">
        <div className="container">
          <div className="section-header">
            <span className="section-eyebrow">// Technical Details</span>
            <h2 className="section-title">Under the Hood</h2>
          </div>
          <div className="specs-grid">
            <div>
              <div className="specs-list">
                <div className="spec-item">
                  <div className="spec-key">Framework</div>
                  <div className="spec-val">
                    <strong>FastAPI</strong> backend · <strong>React + Vite</strong> frontend
                  </div>
                </div>
                <div className="spec-item">
                  <div className="spec-key">DL Runtime</div>
                  <div className="spec-val">
                    <span className="mono">PyTorch 2.x</span> · CUDA 11.8 · CPU fallback
                  </div>
                </div>
                <div className="spec-item">
                  <div className="spec-key">Model 1</div>
                  <div className="spec-val">
                    <strong>First Order Motion Model</strong> — vox-cpk.pth.tar checkpoint
                  </div>
                </div>
                <div className="spec-item">
                  <div className="spec-key">Model 2</div>
                  <div className="spec-val">
                    <strong>Wav2Lip GAN</strong> — wav2lip_gan.pth checkpoint
                  </div>
                </div>
                <div className="spec-item">
                  <div className="spec-key">Model 3</div>
                  <div className="spec-val">
                    <strong>SadTalker</strong> — full audio-driven head animation
                  </div>
                </div>
                <div className="spec-item">
                  <div className="spec-key">BG Removal</div>
                  <div className="spec-val">
                    <span className="mono">rembg</span> using <strong>U2Net</strong> — runs 100% local
                  </div>
                </div>
                <div className="spec-item">
                  <div className="spec-key">Task Queue</div>
                  <div className="spec-val">
                    <strong>Celery + Redis</strong> for async generation jobs
                  </div>
                </div>
                <div className="spec-item">
                  <div className="spec-key">Video Processing</div>
                  <div className="spec-val">
                    <strong>FFmpeg</strong> — H.264, VP9, GIF encoding
                  </div>
                </div>
                <div className="spec-item">
                  <div className="spec-key">Training Data</div>
                  <div className="spec-val">
                    <strong>VoxCeleb</strong>, <strong>LRW</strong> — free academic datasets
                  </div>
                </div>
                <div className="spec-item">
                  <div className="spec-key">Deployment</div>
                  <div className="spec-val">
                    <strong>Docker Compose</strong> with NVIDIA GPU passthrough
                  </div>
                </div>
              </div>
            </div>
            <div>
              <div className="terminal-box">
                <div className="terminal-header">
                  <div className="terminal-dots">
                    <div className="td td-r" />
                    <div className="td td-y" />
                    <div className="td td-g" />
                  </div>
                  <span className="terminal-title">setup.sh · bash</span>
                </div>
                <div className="terminal-body">
                  <span className="t-comment"># SynthFace Local Setup</span>
                  <br />
                  <span className="t-prompt">$</span> <span className="t-cmd">bash setup.sh</span>
                  <br />
                  <span className="t-out">→ Creating Python virtualenv...</span>
                  <br />
                  <span className="t-ok">✓ venv created</span>
                  <br />
                  <span className="t-out">→ Installing PyTorch (CUDA 11.8)...</span>
                  <br />
                  <span className="t-ok">✓ torch==2.1.0+cu118</span>
                  <br />
                  <span className="t-out">→ Cloning FOMM repo...</span>
                  <br />
                  <span className="t-ok">✓ first-order-model cloned</span>
                  <br />
                  <span className="t-out">→ Downloading vox-cpk.pth.tar...</span>
                  <br />
                  <span className="t-ok">✓ 229MB checkpoint saved</span>
                  <br />
                  <span className="t-out">→ Cloning Wav2Lip repo...</span>
                  <br />
                  <span className="t-ok">✓ Wav2Lip cloned</span>
                  <br />
                  <span className="t-out">→ Downloading wav2lip_gan.pth...</span>
                  <br />
                  <span className="t-ok">✓ 422MB checkpoint saved</span>
                  <br />
                  <span className="t-out">→ Starting Redis...</span>
                  <br />
                  <span className="t-ok">✓ Redis running on :6379</span>
                  <br />
                  <span className="t-out">→ Starting FastAPI server...</span>
                  <br />
                  <span className="t-ok">✓ API running on http://localhost:8000</span>
                  <br />
                  <span className="t-out">→ Starting React frontend...</span>
                  <br />
                  <span className="t-ok">✓ UI running on http://localhost:5173</span>
                  <br />
                  <span className="t-info">Ready! Open http://localhost:5173</span>
                  <br />
                  <span className="t-prompt">$</span> <span className="t-cursor" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <footer>
        <div className="container">
          <div className="footer-inner">
            <div className="footer-top">
              <div className="footer-brand">
                <div className="footer-logo">🎭 SynthFace</div>
                <div className="footer-tagline">
                  AI Talking Head Synthesizer — 100% local, open source, no API costs.
                </div>
              </div>
              <div className="footer-links">
                <div className="footer-col">
                  <div className="footer-col-title">Models</div>
                  <span className="footer-link">First Order Motion Model</span>
                  <span className="footer-link">Wav2Lip GAN</span>
                  <span className="footer-link">SadTalker</span>
                  <span className="footer-link">U2Net (rembg)</span>
                </div>
                <div className="footer-col">
                  <div className="footer-col-title">Stack</div>
                  <span className="footer-link">FastAPI Backend</span>
                  <span className="footer-link">React + Vite</span>
                  <span className="footer-link">Celery + Redis</span>
                  <span className="footer-link">Docker Compose</span>
                </div>
                <div className="footer-col">
                  <div className="footer-col-title">Datasets</div>
                  <span className="footer-link">VoxCeleb</span>
                  <span className="footer-link">LRW (Lip Reading)</span>
                  <span className="footer-link">COCO (optional)</span>
                  <span className="footer-link">WikiArt (optional)</span>
                </div>
              </div>
            </div>
            <div className="footer-bottom">
              <span>SynthFace · Built with PyTorch · Open Source · Local-first AI</span>
              <div className="footer-badges">
                <span className="f-badge">No API</span>
                <span className="f-badge">GPU Ready</span>
                <span className="f-badge">MIT License</span>
                <span className="f-badge">Python 3.10+</span>
              </div>
            </div>
          </div>
        </div>
      </footer>

      {toast ? (
        <div
          style={{
            position: "fixed",
            bottom: 24,
            right: 24,
            maxWidth: 320,
            padding: "12px 16px",
            borderRadius: 10,
            zIndex: 10000,
            fontSize: 13,
            lineHeight: 1.4,
            background: toast.err ? "rgba(127,29,29,0.95)" : "rgba(30,27,75,0.95)",
            color: "#f0f4ff",
            boxShadow: "0 8px 32px rgba(0,0,0,0.4)",
          }}
        >
          {toast.msg}
        </div>
      ) : null}
    </>
  );
}
