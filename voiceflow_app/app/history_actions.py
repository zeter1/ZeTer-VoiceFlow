"""Validate history requests and send a single page to WebView2."""


class HistoryActionsMixin:
    def send_history(self, query="", offset=0):
        if type(query) is not str or len(query) > 500 or type(offset) is not int or not 0 <= offset <= 1000000:
            raise ValueError("query")
        rows = self.history.records(self.settings.history_days, query, offset)
        self.web.send({"records": rows[:50], "more": len(rows) > 50, "offset": offset})
