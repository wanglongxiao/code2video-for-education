"""Self-contained per-video sources; movable without the generation cache."""
from copy import deepcopy
import json
from pathlib import Path
import shutil

from ..runtime import digest
from ..visuals.uploads import asset_dir


def write_project(prepared, root, directory):
    project=deepcopy(prepared);root=Path(root);directory=Path(directory)
    project["project_format"]="code2video-project-v1"
    def copy(source, group, expected):
        source=Path(source)
        if not source.is_file() or digest(source)!=expected:
            raise ValueError("Project source changed after preparation.")
        dest=directory/"assets"/group/(expected+source.suffix.lower())
        dest.parent.mkdir(parents=True,exist_ok=True)
        if source.resolve()!=dest.resolve():shutil.copyfile(source,dest)
        return dest.relative_to(directory).as_posix()
    for s in project["speech"]:
        s["path"]=copy(root/s["path"],"speech",s["sha256"])
    for a in project.get("scene_artwork",{}).values():
        a["path"]=copy(root/a["path"],"artwork",a["sha256"])
    project["illustration"]=next(iter(project.get("scene_artwork",{}).values()),None)
    media=project.get("production_media") or {}
    for role in ("characters","backgrounds"):
        for a in media.get(role,[]):
            source=a.get("path") or asset_dir(root)/(a["texture"]+".png")
            a["path"]=copy(source,"production",a["texture"])
    ref=media.get("reference")
    if ref and ref.get("storyboard"):
        src=ref.get("path") or asset_dir(root)/(ref["storyboard"]+".jpg")
        ref["path"]=copy(src,"reference",ref["storyboard"])
    (directory/"prepared.json").write_text(json.dumps(project,indent=2,ensure_ascii=False))
    (directory/"options.json").write_text(json.dumps(project["options"],indent=2))
    (directory/"REPRODUCE.md").write_text(
        "# Reprocess this lesson\n\nKeep this folder and its assets together. Edit lesson and timeline fields in "
        "`prepared.json` only after checking narration and timing. Reuse the original audio for layout edits:\n\n"
        "```bash\ncode2video render --prepared /path/to/this-project/prepared.json --output /path/to/new-output\n```\n\n"
        "Every asset is checked by SHA-256. No model calls are required. Runtime dependencies and the Skill "
        "are installed separately. Saved, validated presenter motion replays without Rhubarb; "
        "changed narration or timing requires fresh alignment. For changed wording, generate "
        "from `lesson.json` and `options.json` to synthesize only changed segments.\n")


def restore_project(data, receipt):
    """Trust hashes and containment, not a project's declared source paths."""
    if data.get("project_format")!="code2video-project-v1":return data
    project=deepcopy(data);base=Path(receipt).resolve().parent
    records=[*project["speech"],*project.get("scene_artwork",{}).values()]
    media=project.get("production_media") or {}
    records += [a for role in ("characters","backgrounds") for a in media.get(role,[])]
    if media.get("reference"):records.append(media["reference"])
    for record in records:
        rel=Path(record["path"])
        p=(base/rel).resolve()
        if rel.is_absolute() or not p.is_relative_to(base) or not p.is_file():
            raise ValueError("Project asset must stay inside its project folder.")
        if digest(p)!=(record.get("texture") or record.get("storyboard") or record["sha256"]):
            raise ValueError("Project asset integrity check failed.")
        record["path"]=str(p)
    project["illustration"]=next(iter(project.get("scene_artwork",{}).values()),None)
    return project
