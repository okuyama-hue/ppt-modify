import styles from './ResultSection.module.css'

export default function ResultSection({ result }) {
  return (
    <section className={styles.card}>
      <h2 className={styles.title}>✅ 処理完了</h2>

      <a
        className={styles.btnDownload}
        href={result.url}
        download="optimized_slides.pptx"
      >
        ⬇️ 処理済み PPTX をダウンロード
      </a>

      {result.previews.length > 0 && (
        <>
          <p className={styles.note}>
            ※ 透明部分は白で表示しています。実際の出力ではテンプレートのデザインが透けて見えます。
          </p>
          <div className={styles.grid}>
            {result.previews.map((b64, i) => (
              <figure key={i} className={styles.item}>
                <img
                  src={`data:image/png;base64,${b64}`}
                  alt={`スライド ${i + 1}`}
                  className={styles.img}
                />
                <figcaption className={styles.caption}>スライド {i + 1}</figcaption>
              </figure>
            ))}
          </div>
        </>
      )}
    </section>
  )
}
