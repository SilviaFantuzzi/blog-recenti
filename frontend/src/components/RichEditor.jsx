import { useMemo, useRef } from "react";
import ReactQuill from "react-quill-new";
import "react-quill-new/dist/quill.snow.css";
import { toast } from "sonner";

export default function RichEditor({ value, onChange, upload }) {
  const ref = useRef(null);
  const modules = useMemo(() => ({
    toolbar: {
      container: [
        [{ header: [2, 3, false] }],
        ["bold", "italic", "underline", "strike"],
        ["blockquote", { list: "ordered" }, { list: "bullet" }],
        ["link", "image"],
        ["clean"],
      ],
      handlers: {
        image: () => {
          const input = document.createElement("input");
          input.type = "file";
          input.accept = "image/*";
          input.onchange = async () => {
            const file = input.files?.[0];
            if (!file) return;
            const t = toast.loading("Uploading image…");
            try {
              const url = await upload(file);
              const q = ref.current.getEditor();
              const range = q.getSelection(true);
              q.insertEmbed(range ? range.index : q.getLength(), "image", url, "user");
              toast.success("Image added", { id: t });
            } catch {
              toast.error("Image upload failed", { id: t });
            }
          };
          input.click();
        },
      },
    },
  }), [upload]);

  return (
    <div className="rich-editor" data-testid="admin-form-content-editor">
      <ReactQuill ref={ref} theme="snow" value={value} onChange={onChange} modules={modules} />
    </div>
  );
}
