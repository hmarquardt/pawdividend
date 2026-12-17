"""Check that evaluation data cannot fit adoption preprocessing."""

import numpy as np
import pandas as pd

from aifurgood.models_adoption import _build_base_features


def test_held_out_categories_do_not_fit_fold_statistics():
    n = 32
    draft_data = {
        "PetID": [f"synthetic_{i}" for i in range(n)],
        "Breed1": [307] * 16 + [777] * 16, "Breed2": [0] * n, "State": [1] * n,
        "Name": [""] * n, "Description": [""] * n,
    }
    other_columns = [
        "Fee", "Type", "Gender", "Color1", "Color2", "Color3", "MaturitySize", "FurLength",
        "Age", "Quantity", "Vaccinated", "Dewormed", "Sterilized", "Health", "VideoAmt", "PhotoAmt",
    ]
    frame = pd.DataFrame({**draft_data, **{key: [0] * n for key in other_columns}})
    aux_fields = [
        "has_sentiment", "sent_score", "sent_mag", "sent_sents", "sent_ents", "has_vision_meta",
        "vis_label_count", "vis_top_score", "vis_has_face", "vis_has_text", "has_primary_img",
        "img_w", "img_h", "img_ar", "img_size_bytes",
    ]
    aux = pd.DataFrame({"PetID": frame["PetID"], **{key: [0] * n for key in aux_fields}})
    fit = np.arange(16)
    full = _build_base_features(frame, aux, train_indices=fit)
    cropped = _build_base_features(frame.iloc[fit], aux, train_indices=fit)
    for key in ("static", "med_text_meta", "fee_photo", "vision_meta", "sentiment"):
        np.testing.assert_array_equal(full[key][fit], cropped[key])
    assert full["static"].shape[1] == cropped["static"].shape[1]


def test_austin_episode_labels_ignore_post_horizon_and_archival_exits():
    import importlib.util

    from aifurgood.config import PROJECT_ROOT

    path = PROJECT_ROOT / "scripts" / "21_revalidate_austin.py"
    spec = importlib.util.spec_from_file_location("austin_phase2b", path)
    assert spec and spec.loader
    study = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(study)
    intake = pd.DataFrame({"animal_id": ["fictional-id"], "datetime": ["2022-01-01 07:00:00"]})
    outcomes = pd.DataFrame({
        "animal_id": ["fictional-id"] * 3,
        "datetime": ["2022-01-10 12:00:00", "2022-02-12 12:00:00", "2023-01-05 12:00:00"],
        "outcome_type": ["Adoption", "Transfer", "Transfer"],
    })
    episode = study.episodes(intake, outcomes).iloc[0]
    assert episode["known"]
    assert episode["label"] == 0
    assert episode["episode_outcome"] == "Adoption"
