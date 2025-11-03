from PyQt6.QtCore import QSortFilterProxyModel, Qt, QRegularExpression

class CustomerFilterProxy(QSortFilterProxyModel):
    def __init__(self) -> None:
        super().__init__()
        self.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.setDynamicSortFilter(True)

    def set_query(self, text: str) -> None:
        self.setFilterRegularExpression(QRegularExpression(text))
        # фильтрует по всем колонкам через filterAcceptsRow
    def filterAcceptsRow(self, source_row, source_parent):
        # фильтруем по объединённой строке значений
        if not self.filterRegularExpression().pattern():
            return True
        model = self.sourceModel()
        cols = model.columnCount()
        blob = " ".join(str(model.index(source_row, c).data() or "") for c in range(cols))
        return self.filterRegularExpression().match(blob).hasMatch()
