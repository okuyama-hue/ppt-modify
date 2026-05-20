import styles from './Slider.module.css'

export default function Slider({ label, value, min, max, disabled, onChange }) {
  return (
    <div className={`${styles.wrap} ${disabled ? styles.disabled : ''}`}>
      <div className={styles.header}>
        <span className={styles.label}>{label}</span>
        <strong className={styles.val}>{value}</strong>
      </div>
      <input
        type="range"
        className={styles.range}
        min={min}
        max={max}
        value={value}
        disabled={disabled}
        onChange={(e) => onChange(Number(e.target.value))}
      />
    </div>
  )
}
