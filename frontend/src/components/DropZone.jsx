import { useRef, useState, useCallback } from 'react'
import styles from './DropZone.module.css'

export default function DropZone({ icon, file, onFile }) {
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)

  const accept = useCallback(
    (f) => {
      if (!f || !f.name.toLowerCase().endsWith('.pptx')) return
      onFile(f)
    },
    [onFile],
  )

  const handleDrop = useCallback(
    (e) => {
      e.preventDefault()
      setDragging(false)
      accept(e.dataTransfer.files[0])
    },
    [accept],
  )

  const cls = [
    styles.zone,
    dragging ? styles.dragging : '',
    file     ? styles.ready   : '',
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <div
      className={cls}
      onClick={() => inputRef.current?.click()}
      onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => e.key === 'Enter' && inputRef.current?.click()}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".pptx"
        className={styles.input}
        onChange={(e) => accept(e.target.files[0])}
      />

      <span className={styles.icon}>{icon}</span>

      {file ? (
        <div className={styles.fileInfo}>
          <span className={styles.fileName}>✓ {file.name}</span>
          <span className={styles.fileSize}>{(file.size / 1024 / 1024).toFixed(1)} MB</span>
        </div>
      ) : (
        <div className={styles.hint}>
          クリックまたはドラッグ&ドロップ
          <br />
          <span className={styles.hintSub}>.pptx ファイル</span>
        </div>
      )}
    </div>
  )
}
