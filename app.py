"""
NotebookLM スライド最適化ツール
"""

import io

import streamlit as st
from PIL import Image
from pptx import Presentation

from processor import (
    annotate_watermark_region,
    composite_on_white,
    extract_slide_image,
    process_presentation,
)

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="NotebookLM スライド最適化",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Sidebar – settings
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("⚙️ 処理設定")

    st.subheader("背景透過")
    remove_bg = st.checkbox("背景を透過処理する", value=True)
    if remove_bg:
        bg_threshold = st.slider(
            "白色判定しきい値",
            min_value=180,
            max_value=255,
            value=230,
            help="この値より明るいピクセルを背景とみなします。値を下げると、より多くの色が透過されます。",
        )
        bg_tolerance = st.slider(
            "背景色の許容範囲",
            min_value=5,
            max_value=80,
            value=30,
            help="コーナーサンプリングした背景色との差がこの値以内のピクセルを透過します。",
        )
    else:
        bg_threshold, bg_tolerance = 230, 30

    st.divider()

    st.subheader("透かし削除")
    remove_wm = st.checkbox("「NotebookLM」透かしを削除する", value=True)
    if remove_wm:
        wm_x = st.slider(
            "水平位置（削除開始 %, 左から）",
            min_value=50,
            max_value=95,
            value=73,
            help="右下の透かし領域の左端位置です。",
        ) / 100.0
        wm_y = st.slider(
            "垂直位置（削除開始 %, 上から）",
            min_value=70,
            max_value=98,
            value=87,
            help="右下の透かし領域の上端位置です。",
        ) / 100.0
    else:
        wm_x, wm_y = 0.73, 0.87

    st.divider()

    st.subheader("🔗 アプリを共有する")
    with st.expander("共有・デプロイ方法を見る"):
        st.markdown("""
**① Streamlit Community Cloud（無料・外部公開）**
1. このリポジトリを GitHub に push
2. [share.streamlit.io](https://share.streamlit.io) にアクセスしてデプロイ
3. 発行された URL を同僚に共有

**② Docker（社内サーバー・プライベート）**
```bash
docker build -t ppt-optimize .
docker run -p 8501:8501 ppt-optimize
```
ブラウザで `http://<サーバーIP>:8501` を開く

**③ ローカル共有（同じネットワーク内）**
```bash
streamlit run app.py --server.address 0.0.0.0
```
同じ Wi-Fi 内から `http://<あなたのIP>:8501` でアクセス可能
""")

# ---------------------------------------------------------------------------
# Main UI
# ---------------------------------------------------------------------------

st.title("📊 NotebookLM スライド最適化ツール")
st.markdown(
    "NotebookLM で生成したスライドを自社テンプレートに適用します。"
    "**背景透過**・**透かし削除**を自動で行い、テンプレートのロゴ・デザインが透けて見えるように合成します。"
)

col_nb, col_tpl = st.columns(2)

with col_nb:
    st.subheader("① NotebookLM スライド")
    nb_file = st.file_uploader(
        "NotebookLM から出力した .pptx をアップロード",
        type=["pptx"],
        key="nb_upload",
    )

with col_tpl:
    st.subheader("② 自社テンプレート")
    tpl_file = st.file_uploader(
        "自社テンプレートの .pptx をアップロード",
        type=["pptx"],
        key="tpl_upload",
    )

# ---------------------------------------------------------------------------
# Processing
# ---------------------------------------------------------------------------

if nb_file and tpl_file:
    # Read once into bytes so we can reuse
    nb_bytes = nb_file.read()
    tpl_bytes = tpl_file.read()

    nb_prs_preview = Presentation(io.BytesIO(nb_bytes))
    tpl_prs_preview = Presentation(io.BytesIO(tpl_bytes))

    n_nb = len(nb_prs_preview.slides)
    n_tpl = len(tpl_prs_preview.slides)

    st.info(f"📄 NotebookLM: **{n_nb} 枚** ／ テンプレート: **{n_tpl} 枚**")

    # Template slide selector
    tpl_slide_idx = 0
    if n_tpl > 1:
        tpl_slide_idx = st.selectbox(
            "ベースにするテンプレートスライドを選択",
            options=list(range(n_tpl)),
            format_func=lambda i: f"スライド {i + 1}",
            index=0,
        )

    # ---------------------------------------------------------------------------
    # Previews
    # ---------------------------------------------------------------------------

    with st.expander("📋 入力スライドのプレビュー", expanded=False):
        tab_nb, tab_tpl = st.tabs(["NotebookLM スライド", "テンプレートスライド"])

        with tab_nb:
            cols = st.columns(min(4, n_nb))
            for i, slide in enumerate(nb_prs_preview.slides):
                img = extract_slide_image(slide)
                if img:
                    disp = composite_on_white(img)
                    if remove_wm:
                        # Show watermark annotation on raw image for clarity
                        ann = annotate_watermark_region(img, wm_x, wm_y)
                        disp = composite_on_white(ann)
                    cols[i % len(cols)].image(
                        disp, caption=f"スライド {i + 1}", use_container_width=True
                    )
                else:
                    cols[i % len(cols)].warning(f"スライド {i + 1}\n（画像なし）")

        with tab_tpl:
            t_cols = st.columns(min(4, n_tpl))
            for i, slide in enumerate(tpl_prs_preview.slides):
                img = extract_slide_image(slide)
                label = f"スライド {i + 1}" + (" ← 使用" if i == tpl_slide_idx else "")
                if img:
                    t_cols[i % len(t_cols)].image(
                        composite_on_white(img), caption=label, use_container_width=True
                    )
                else:
                    t_cols[i % len(t_cols)].info(f"{label}\n（画像なし / 背景のみ）")

    st.divider()

    # ---------------------------------------------------------------------------
    # Run button
    # ---------------------------------------------------------------------------

    if st.button("🚀 処理を開始する", type="primary", use_container_width=True):
        progress_bar = st.progress(0.0, text="処理中...")
        status = st.empty()

        def _progress(current: int, total: int) -> None:
            pct = current / total if total > 0 else 1.0
            progress_bar.progress(pct, text=f"スライド {current}/{total} を処理中...")

        try:
            out_prs, previews = process_presentation(
                Presentation(io.BytesIO(nb_bytes)),
                Presentation(io.BytesIO(tpl_bytes)),
                remove_bg=remove_bg,
                bg_threshold=bg_threshold,
                bg_tolerance=bg_tolerance,
                remove_wm=remove_wm,
                wm_x_pct=wm_x,
                wm_y_pct=wm_y,
                template_slide_idx=tpl_slide_idx,
                progress_callback=_progress,
            )

            out_buf = io.BytesIO()
            out_prs.save(out_buf)
            out_buf.seek(0)

            progress_bar.progress(1.0, text="完了！")
            st.success("✅ 処理が完了しました。")

            # Show processed previews
            valid_previews = [(i, p) for i, p in enumerate(previews) if p is not None]
            if valid_previews:
                st.subheader("処理後プレビュー")
                st.caption("※ 透明部分は白背景で表示しています。実際の出力ではテンプレートが透けて見えます。")
                preview_cols = st.columns(min(4, len(valid_previews)))
                for col_i, (slide_i, prev) in enumerate(valid_previews):
                    preview_cols[col_i % len(preview_cols)].image(
                        composite_on_white(prev),
                        caption=f"スライド {slide_i + 1}",
                        use_container_width=True,
                    )
            else:
                st.warning(
                    "スライドから画像が抽出できませんでした。"
                    "NotebookLM のエクスポート形式を確認してください。"
                )

            st.divider()
            st.download_button(
                label="📥 処理済み PPTX をダウンロード",
                data=out_buf.getvalue(),
                file_name="optimized_slides.pptx",
                mime=(
                    "application/vnd.openxmlformats-officedocument"
                    ".presentationml.presentation"
                ),
                use_container_width=True,
                type="primary",
            )

        except Exception as exc:
            progress_bar.empty()
            st.error(f"❌ エラーが発生しました: {exc}")
            with st.expander("詳細（エラートレース）"):
                st.exception(exc)

else:
    st.info("👆 両方のファイルをアップロードすると処理を開始できます。")

    # Usage guide
    with st.expander("📖 使い方"):
        st.markdown("""
1. **① NotebookLM スライド** に、NotebookLM でエクスポートした `.pptx` ファイルをアップロード
2. **② 自社テンプレート** に、会社のテンプレート `.pptx` をアップロード
3. 左サイドバーで「背景透過」「透かし削除」の設定を調整（デフォルトで動作します）
4. **「処理を開始する」** ボタンを押す
5. プレビューを確認し、**「処理済み PPTX をダウンロード」** で取得

### 処理内容
| 処理 | 説明 |
|------|------|
| **背景透過** | スライド画像の白背景を透明にし、テンプレートのロゴ・背景を透かして表示 |
| **透かし削除** | 右下の「NotebookLM」ロゴを透明化して削除 |
| **テンプレート合成** | 選択したテンプレートスライドをベースに、処理済みコンテンツを重ねる |

### 注意事項
- NotebookLM がスライドを**画像**として埋め込んでいる場合に最も効果的です
- 背景色が複雑なスライドは「背景色の許容範囲」を調整してください
- テンプレートのロゴは最前面に配置されるため、必ず表示されます
""")
