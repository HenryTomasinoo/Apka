import streamlit as st
import streamlit.components.v1 as components

# Ustawienia strony Streamlit
st.set_page_config(
    page_title="Rally Game 2.2 – Mountain Rally",
    page_icon="🏎️",
    layout="centered"
)

st.title("🏎️ Mountain Rally on Streamlit")
st.write("Gra rajdowa dostosowana do uruchamiania bezpośrednio w przeglądarce za pomocą Streamlit.")

# Twój oryginalny kod HTML/JS z gry (zoptymalizowany pod kątem braku marginesów zewnętrznych)
game_html = r"""
<div id="rally11" style="max-width:960px;margin:0 auto;background:#15191d;padding:10px;border-radius:10px;color:white;font-family:Arial">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:5px;margin-bottom:7px">
    <b style="font-size:18px">RALLY GAME 2.2 – MOUNTAIN RALLY</b>
    <span id="rally11hud" style="font-family:monospace;font-size:13px;font-weight:bold;color:#fff">80 KM/H | 0 m</span>
  </div>

  <canvas id="rally11canvas" width="320" height="240"
    style="display:block;width:100%;height:auto;image-rendering:pixelated;border:2px solid #777;border-radius:5px;background:#4e9bd8"></canvas>

  <div style=
