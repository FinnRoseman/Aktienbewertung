"""Durchlauf der kompletten App mit einer Streamlit-Attrappe (ohne Browser, ohne Internet).

Prüft, dass app.py für verschiedene Unternehmenstypen ohne Fehler durchläuft und Ergebnisse anzeigt.
"""
import importlib.util
import os
import runpy
import sys
import types

import pandas as pd
import pytest

import fake_yf

APP = os.path.join(os.path.dirname(os.path.dirname(__file__)), "app.py")


class Stop(Exception):
    pass


class SessionState(dict):
    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError as e:
            raise AttributeError(k) from e

    def __setattr__(self, k, v):
        self[k] = v


class Behaelter:
    """Kontextmanager für sidebar, tabs, columns, expander …"""

    def __init__(self, st):
        self._st = st

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def __getattr__(self, name):
        return getattr(self._st, name)


def streamlit_attrappe(state: SessionState, absenden: bool):
    st = types.ModuleType("streamlit")
    st.session_state = state
    st.aufrufe = []

    def protokoll(name):
        def fn(*a, **k):
            st.aufrufe.append((name, a, k))
        return fn

    for n in ["set_page_config", "header", "caption", "divider", "title", "markdown", "subheader",
              "warning", "info", "error", "success", "metric"]:
        setattr(st, n, protokoll(n))

    def widget(key, value):
        if key is None:
            return value
        if key not in state:
            state[key] = value
        return state[key]

    def dataframe(df, **k):
        assert isinstance(df, pd.DataFrame)
        df.to_string()
        st.aufrufe.append(("dataframe", (df,), k))

    def plotly_chart(fig, **k):
        fig.pruefen()
        st.aufrufe.append(("plotly_chart", (fig,), k))

    def selectbox(label, options, index=0, format_func=str, key=None, **k):
        [format_func(o) for o in options]
        return widget(key, options[index])

    def slider(label, min_value=None, max_value=None, value=None, key=None, **k):
        assert min_value <= value <= max_value
        return widget(key, value)

    def number_input(label, min_value=None, max_value=None, value=None, step=None, key=None, **k):
        assert value is not None
        assert type(step) is type(value) or step is None, f"{label}: value/step-Typen gemischt"
        if min_value is not None:
            assert type(min_value) is type(value), f"{label}: min/value-Typen gemischt"
        return widget(key, value)

    def stop():
        raise Stop()

    st.dataframe = dataframe
    st.plotly_chart = plotly_chart
    st.selectbox = selectbox
    st.slider = slider
    st.number_input = number_input
    st.text_input = lambda label, value="", key=None, **k: widget(key, value)
    st.checkbox = lambda label, value=False, key=None, **k: widget(key, value)
    st.toggle = lambda label, value=False, key=None, **k: widget(key, value)

    def pills(label, options, key=None, format_func=str, **k):
        [format_func(o) for o in options]
        return widget(key, None)

    st.pills = pills
    st.container = lambda **k: Behaelter(st)
    st.radio = lambda label, options, key=None, **k: widget(key, options[0])
    st.data_editor = lambda data, key=None, **k: widget(key, data.copy())
    st.button = lambda label, **k: False
    st.form_submit_button = lambda label, **k: absenden
    st.columns = lambda spec, **k: [Behaelter(st) for _ in range(spec if isinstance(spec, int) else len(spec))]
    st.tabs = lambda labels: [Behaelter(st) for _ in labels]
    st.form = lambda name, **k: Behaelter(st)
    st.spinner = lambda text="", **k: Behaelter(st)
    st.expander = lambda label, expanded=False: Behaelter(st)
    st.sidebar = Behaelter(st)
    st.stop = stop
    st.rerun = stop
    st.cache_data = lambda *a, **k: (lambda fn: fn)
    st.column_config = types.SimpleNamespace(NumberColumn=lambda *a, **k: ("NumberColumn", a, k))
    return st


def plotly_attrappe():
    """Minimale plotly-Attrappe mit Prüfung der verwendeten Parameter (nur falls plotly fehlt)."""
    erlaubt = {
        "Bar": {"x", "y", "base", "orientation", "showlegend", "marker", "hovertemplate", "name", "width"},
        "Scatter": {"x", "y", "mode", "showlegend", "hoverinfo", "marker", "line", "hovertemplate", "name",
                    "text", "textposition", "textfont", "cliponaxis"},
    }

    def spur(typ):
        def fn(**k):
            unbekannt = set(k) - erlaubt[typ]
            assert not unbekannt, f"{typ}: unbekannte Parameter {unbekannt}"
            return (typ, k)
        return fn

    LINIE = {"line_dash", "line_color", "line_width", "annotation_text", "annotation_position",
             "annotation_font_color"}

    class Figure:
        def __init__(self, data=None):
            self.spuren = [data] if data else []
            self.layout = {}

        def add_trace(self, t):
            self.spuren.append(t)

        def add_vline(self, x, **k):
            assert set(k) <= LINIE, set(k) - LINIE

        def add_hline(self, y, **k):
            assert set(k) <= LINIE, set(k) - LINIE

        def update_layout(self, **k):
            self.layout.update(k)

        def pruefen(self):
            assert self.spuren

    go = types.ModuleType("plotly.graph_objects")
    go.Figure, go.Bar, go.Scatter = Figure, spur("Bar"), spur("Scatter")
    plotly = types.ModuleType("plotly")
    plotly.graph_objects = go
    return plotly, go


@pytest.fixture
def umgebung(monkeypatch):
    monkeypatch.setitem(sys.modules, "yfinance", fake_yf)
    if importlib.util.find_spec("plotly") is None:
        plotly, go = plotly_attrappe()
        monkeypatch.setitem(sys.modules, "plotly", plotly)
        monkeypatch.setitem(sys.modules, "plotly.graph_objects", go)
    else:
        import plotly.graph_objects as go
        monkeypatch.setattr(go.Figure, "pruefen", lambda self: self.to_dict(), raising=False)

    def starten(state, absenden):
        st = streamlit_attrappe(state, absenden)
        monkeypatch.setitem(sys.modules, "streamlit", st)
        try:
            runpy.run_path(APP, run_name="__main__")
        except Stop:
            pass
        return st
    return starten


def _namen(st):
    return [a[0] for a in st.aufrufe]


def test_startseite_ohne_ticker(umgebung):
    st = umgebung(SessionState(), absenden=False)
    assert "firma" not in st.session_state
    assert any("ab-start" in str(a[1][0]) for a in st.aufrufe if a[0] == "markdown")


def test_neuer_ticker_beim_ersten_absenden(umgebung):
    """Ein zweiter Ticker muss beim ersten Absenden geladen werden (Feld mit festem Schlüssel)."""
    state = SessionState(ticker_feld="AAPL")
    umgebung(state, absenden=True)
    assert state["firma"].ticker == "AAPL"
    state["ticker_feld"] = "phrm"
    umgebung(state, absenden=True)
    assert state["firma"].ticker == "PHRM"


def test_beispiel_auswahl_startet_bewertung(umgebung):
    state = SessionState(bsp="AAPL", auto_los=True, ticker_feld="AAPL")
    umgebung(state, absenden=False)
    assert state["firma"].ticker == "AAPL"
    assert "auto_los" not in state


def test_fehler_behaelt_alte_firma(umgebung):
    state = SessionState(ticker_feld="AAPL")
    umgebung(state, absenden=True)
    state["ticker_feld"] = "GIBTESNICHT"
    st = umgebung(state, absenden=True)
    assert state["firma"].ticker == "AAPL"
    assert any(a[0] == "error" for a in st.aufrufe)


@pytest.mark.parametrize("ticker", ["AAPL", "TESTBANK.DE", "PHRM"])
def test_bewertung_laeuft_durch(umgebung, ticker):
    state = SessionState(ticker_feld=ticker)
    st = umgebung(state, absenden=True)
    assert state["firma"].ticker == ticker
    namen = _namen(st)
    assert "plotly_chart" in namen and "metric" in namen
    urteil = [a for a in st.aufrufe if a[0] == "markdown" and "ab-urteil" in str(a[1][0])]
    assert urteil, "Kein Bewertungsurteil angezeigt"
    assert any("Methodenmix" in str(a[1][0]) for a in st.aufrufe if a[0] == "markdown")
    # zweiter Durchlauf mit geänderten Annahmen (wie nach einer Eingabe im Browser)
    state["a_endwert"] = "Exit-Multiple"
    state["a_mos"] = 0.3 * 100
    st2 = umgebung(state, absenden=False)
    assert "plotly_chart" in _namen(st2)


def test_leere_peers(umgebung):
    state = SessionState(ticker_feld="AAPL")
    umgebung(state, absenden=True)
    state["peer_text"] = ""
    st = umgebung(state, absenden=False)
    assert any("Keine Peers" in str(a[1]) for a in st.aufrufe if a[0] == "info")
