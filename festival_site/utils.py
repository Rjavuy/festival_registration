"""Общие примеси классовых представлений (ПР13)."""


class DataMixin:
    """Унифицировать заголовки, пагинацию и контекст представлений."""

    # Заголовок страницы по умолчанию; задаётся в классе представления.
    title_page = None

    # Количество записей на странице для классов-списков.
    paginate_by = 3

    # Дополнительные статические данные для шаблона.
    extra_context = {}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Копируем словарь, чтобы заголовок одного представления
        # не изменял extra_context других представлений.
        self.extra_context = dict(self.extra_context)
        if self.title_page:
            self.extra_context["title"] = self.title_page

    def get_mixin_context(self, context, **kwargs):
        """Добавить заголовок и дополнительные значения в контекст."""
        if self.title_page:
            context["title"] = self.title_page
        context.update(kwargs)
        return context
