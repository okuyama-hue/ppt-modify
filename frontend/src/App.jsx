import { useState, useCallback, useRef } from 'react'
import DropZone from './components/DropZone'
import Settings from './components/Settings'
import ResultSection from './components/ResultSection'
import styles from './App.module.css'

const DEFAULT_SETTINGS = {
  removeBg:    true,
  bgThreshold: 230,
  bgTolerance: 30,
  removeWm:    true,
  wmX:         73,
  wmY:         87,
}

export default function App() {
  const [nbFile,   setNbFile]   = useState(null)
  const [tplFile,  setTplFile]  = useState(null)
  const [settings, setSettings] = useState(DEFAULT_SETTINGS)
  const [phase,    setPhase]    = useState('idle')   // idle | loading | success | error
  const [progress, setProgress] = useState(0)
  const [result,   setResult]   = useState(null)
  const [error,    setError]    = useState('')
  const timerRef = useRef(null)

  const canProcess = nbFile && tplFile && phase !== 'loading'

  const handleProcess = useCallback(async () => {
    if (!canProcess) return

    setPhase('loading')
    setResult(null)
    setError('')
    setProgress(0)

    const fd = new FormData()
    fd.append('nb_file',      nbFile)
    fd.append('tpl_file',     tplFile)
    fd.append('remove_bg',    settings.removeBg)
    fd.append('bg_threshold', settings.bgThreshold)
    fd.append('bg_tolerance', settings.bgTolerance)
    fd.append('remove_wm',    settings.removeWm)
    fd.append('wm_x_pct',     settings.wmX / 100)
    fd.append('wm_y_pct',     settings.wmY / 100)

    let pct = 0
    timerRef.current = setInterval(() => {
      pct = Math.min(pct + Math.random() * 5, 88)
      setProgress(Math.round(pct))
    }, 280)

    try {
      const res = await fetch('/api/process', { method: 'POST', body: fd })
      clearInterval(timerRef.current)
      setProgress(100)

      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: 'サーバーエラーが発生しました' }))
        throw new Error(err.detail ?? 'サーバーエラー')
      }

      const data = await res.json()

      const bytes = Uint8Array.from(atob(data.pptx_b64), c => c.charCodeAt(0))
      const blob  = new Blob([bytes], {
        type: 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
      })

      setResult({ url: URL.createObjectURL(blob), previews: data.previews })
      setPhase('success')
    } catch (e) {
      clearInterval(timerRef.current)
      setError(e.message)
      setPhase('error')
    }
  }, [canProcess, nbFile, tplFile, settings])

  return (
    <div className={styles.app}>
      <header className={styles.header}>
        <div className={styles.headerInner}>
          <h1 className={styles.headerTitle}>📊 NotebookLM スライド最適化</h1>
          <p className={styles.headerSub}>
            背景透過・透かし削除を自動処理して、自社テンプレートに合成します
          </p>
        </div>
      </header>

      <main className={styles.main}>

        {/* Upload */}
        <section className={styles.card}>
          <h2 className={styles.cardTitle}>📁 ファイルをアップロード</h2>
          <div className={styles.uploadGrid}>
            <div>
              <p className={styles.uploadLabel}>① NotebookLM スライド</p>
              <DropZone icon="📄" file={nbFile} onFile={setNbFile} />
            </div>
            <div>
              <p className={styles.uploadLabel}>② 自社テンプレート</p>
              <DropZone icon="🏢" file={tplFile} onFile={setTplFile} />
            </div>
          </div>
        </section>

        {/* Settings */}
        <Settings settings={settings} onChange={setSettings} />

        {/* Action */}
        <section className={styles.card}>
          <button
            className={styles.btnProcess}
            disabled={!canProcess}
            onClick={handleProcess}
          >
            {phase === 'loading' ? '⏳ 処理中...' : '🚀 処理を開始する'}
          </button>

          {phase === 'loading' && (
            <div className={styles.progressWrap}>
              <div className={styles.progressLabel}>
                サーバーで処理中… <strong>{progress}%</strong>
              </div>
              <div className={styles.progressTrack}>
                <div className={styles.progressBar} style={{ width: `${progress}%` }} />
              </div>
            </div>
          )}

          {phase === 'success' && (
            <p className={`${styles.status} ${styles.statusSuccess}`}>
              ✅ {result?.previews.length} 枚のスライドを処理しました。
            </p>
          )}
          {phase === 'error' && (
            <p className={`${styles.status} ${styles.statusError}`}>❌ {error}</p>
          )}
        </section>

        {/* Result */}
        {result && <ResultSection result={result} />}

        {/* Guide */}
        <details className={styles.card}>
          <summary className={styles.detailsSummary}>
            📖 使い方 / チームへの共有方法
          </summary>
          <div className={styles.guideBody}>
            <p><strong>使い方</strong></p>
            <ol>
              <li>NotebookLM でエクスポートした <code>.pptx</code> をアップロード</li>
              <li>自社テンプレートの <code>.pptx</code> をアップロード</li>
              <li>設定を調整し「処理を開始する」をクリック</li>
              <li>処理済みファイルをダウンロード</li>
            </ol>
            <p><strong>チームへの共有</strong></p>
            <ul>
              <li><strong>社内サーバー（Docker）:</strong>{' '}
                <code>docker build -t ppt-app . &amp;&amp; docker run -p 8000:8000 ppt-app</code>
              </li>
              <li><strong>外部公開（無料）:</strong> Railway / Render.com にリポジトリを接続してデプロイ</li>
              <li><strong>ローカル LAN:</strong>{' '}
                <code>uvicorn main:app --host 0.0.0.0</code> → 同じ Wi-Fi 内から直接アクセス
              </li>
            </ul>
          </div>
        </details>

      </main>
    </div>
  )
}
