"""Load only the requested operation."""
import sys,json
def dispatch(command,*args):
    if command=="scope":
        from revision_scope import scope
        return scope(*args)
    if command=="comparecut":
        from comparecut import comparecut
        return comparecut(*args)
    if command=="attach":
        from attachment import attach
        return attach(*args)
    if command=='layer':
        from composite import layer
        return layer(*args)
    if command in ('style','sidecar'):
        import captions_style
        return getattr(captions_style,command)(*args)
    if command in ('compare','grade'):
        import color_ops
        return getattr(color_ops,command)(*args)
    if command in ("ripple","stabilize"):
        import picture_ops
        return getattr(picture_ops,command)(*args)
    if command in ('duck','repair','matchlevel','accents','soften','spot'):
        import finishing_audio
        return getattr(finishing_audio,command)(*args)
    if command in ('trace','applytrack'):
        from tracking import trace,apply
        return (trace if command=='trace' else apply)(*args)
    raise ValueError('Unknown operation')
if __name__=='__main__':
    try:
        result=dispatch(*sys.argv[1:])
        if result is not None:print(json.dumps(result,default=str))
    except (ValueError,OSError,TypeError,IndexError,KeyError) as exc:sys.exit(str(exc))
