from django import forms


class LoadGraphForm(forms.Form):
    source = forms.ChoiceField(label="Izvor podataka")
    visualizer = forms.ChoiceField(label="Vizualizator")
    method = forms.ChoiceField(
        choices=[("path", "Putanja do fajla"), ("upload", "Izaberi fajl")],
        initial="path",
        widget=forms.RadioSelect,
    )
    path = forms.CharField(label="Putanja do fajla", required=False)
    file = forms.FileField(label="Fajl sa podacima", required=False)

    def __init__(self, *args, sources, visualizers, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["source"].choices = [(name, name.upper()) for name in sources]
        self.fields["visualizer"].choices = [
            (name, name.replace("-", " ").title()) for name in visualizers
        ]
        self.fields["path"].widget.attrs["placeholder"] = "C:\\podaci\\primer.xml"

    def clean(self):
        data = super().clean()
        if data.get("method") == "path" and not data.get("path"):
            self.add_error("path", "Unesite putanju do fajla.")
        if data.get("method") == "upload" and not data.get("file"):
            self.add_error("file", "Izaberite fajl sa računara.")
        return data
