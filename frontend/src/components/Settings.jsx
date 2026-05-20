import Slider from './Slider'
import styles from './Settings.module.css'

export default function Settings({ settings, onChange }) {
  const set = (key) => (val) => onChange((prev) => ({ ...prev, [key]: val }))

  return (
    <section className={styles.card}>
      <details open>
        <summary className={styles.summary}>⚙️ 処理設定</summary>

        <div className={styles.body}>
          {/* Background removal */}
          <div className={styles.group}>
            <h3 className={styles.groupTitle}>背景透過</h3>

            <label className={styles.toggle}>
              <input
                type="checkbox"
                checked={settings.removeBg}
                onChange={(e) => set('removeBg')(e.target.checked)}
              />
              <span>背景を透過処理する</span>
            </label>

            <Slider
              label="白色判定しきい値"
              value={settings.bgThreshold}
              min={180}
              max={255}
              disabled={!settings.removeBg}
              onChange={set('bgThreshold')}
            />
            <Slider
              label="背景色の許容範囲"
              value={settings.bgTolerance}
              min={5}
              max={80}
              disabled={!settings.removeBg}
              onChange={set('bgTolerance')}
            />
          </div>

          {/* Watermark removal */}
          <div className={styles.group}>
            <h3 className={styles.groupTitle}>透かし削除（右下の NotebookLM ロゴ）</h3>

            <label className={styles.toggle}>
              <input
                type="checkbox"
                checked={settings.removeWm}
                onChange={(e) => set('removeWm')(e.target.checked)}
              />
              <span>透かしを削除する</span>
            </label>

            <Slider
              label="削除開始・横（左から %）"
              value={settings.wmX}
              min={50}
              max={95}
              disabled={!settings.removeWm}
              onChange={set('wmX')}
            />
            <Slider
              label="削除開始・縦（上から %）"
              value={settings.wmY}
              min={70}
              max={98}
              disabled={!settings.removeWm}
              onChange={set('wmY')}
            />
          </div>
        </div>
      </details>
    </section>
  )
}
