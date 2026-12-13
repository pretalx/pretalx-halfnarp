from django.forms import CharField, DateField, URLField
from django.utils.translation import gettext_lazy as _
from hierarkey.forms import HierarkeyForm
from i18nfield.forms import I18nFormMixin

from pretalx.common.forms.widgets import HtmlDateInput


class HalfnarpSettingsForm(I18nFormMixin, HierarkeyForm):
    halfnarp_allow_voting_until = DateField(
        help_text=_(
            "Voting closes at midnight at the selected day. If unset, "
            "voting is allowed until a schedule is released."
        ),
        label=_("Allow votes until"),
        required=False,
        widget=HtmlDateInput,
    )
    halfnarp_hub_import_url = URLField(
        label=_("Hub import URL"),
        help_text=_(
            "Optional. The Hub favorites import URL for this schedule, including "
            "the schedule slug. Leave empty to disable transfer to the Hub."
        ),
        required=False,
    )
    halfnarp_hub_conference_slug = CharField(
        label=_("Hub conference slug"),
        help_text=_(
            "Only needed if the Hub conference slug differs from this event's slug."
        ),
        required=False,
    )
