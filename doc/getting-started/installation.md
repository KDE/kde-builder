# Installation

```{note}
If you plan to work on KDE Builder, see the [](#dev-env-setup) section instead.
```

## Tagged Releases

KDE Builder [tags] releases semi-periodically. You can install them by following
the instructions in this section.


[tags]: https://invent.kde.org/sdk/kde-builder/-/tags


### Distro Packages

Installing KDE Builder through the package manager of your Linux distribution
should provide the best integration with your operating system, and should also
take care of updating KDE Builder automatically.

These Linux distributions provide packages for KDE Builder:

- [Arch Linux](https://archlinux.org/packages/extra/any/kde-builder/)

To install KDE Builder using this method, follow the guidance provided by the
documentation for your specific distribution.

Should the package for your distro be significantly out of date, you may want to
consider [installing KDE Builder as a Python package](#python-packages) instead.


(python-packages)=
### Python Packages

KDE Builder is a standard Python package, and can therefore be installed using
the Python package manager of your choice.

```{note}
This installation method will only install the Python package. You will have to
install shell completions manually.
```

You can use [uv] to install KDE Builder along with a supported Python version:

{{ install_with_uv_command }}

You can also use [pipx] if you prefer:

{{ install_with_pip_command }}

To upgrade from older versions, simply re-run the chosen command, replacing the
version as needed.


[pipx]: https://pipx.pypa.io
[uv]: https://docs.astral.sh/uv/


## Development Versions

Development versions of KDE Builder can be installed by performing a [Python
package installation](#python-packages), replacing {{ git_tag_code }} with
{{ default_branch_code }} or some other Git reference.

You may also want to consider following the [](#dev-env-setup) guide.
