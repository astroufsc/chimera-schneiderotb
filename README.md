# Schneiderotb

Chimera plugin for Schneider Advantys OTB I/O modules (switch, lamp, fan)

This is a plugin for the [Chimera observatory control system](https://github.com/astroufsc/chimera).

## Installation

```bash
pip install -U chimera_schneiderotb
```

Or install from source:

```bash
pip install -U git+https://github.com/astroufsc/chimera-schneiderotb.git
```

## Configuration Example

Add the following to your `chimera.config` file:


```yaml
instruments:
    - name: switch
      type: SchneiderOTBSwitch
      device: 192.168.1.20   # required
      output: 6
      unit_id: 0             # Modbus unit id (default 0)
```

`unit_id` defaults to 0, which is what the Python 2 version of this plugin
sent. pymodbus 3.7 and later send 1 unless told otherwise. A Modbus exception
reply raises a `ChimeraException` that names the unit and the register.

`SchneiderOTBLamp` (calibration lamp) and `SchneiderOTBFan` reuse the same
switch driver; configure them the same way with the appropriate `output`.
`SchneiderOTBFan` resolves as `/Fan/0`, the default `--fan` of `chimera-dome`
and `chimera-tel`.




## Development

### Setup Development Environment

```bash
# Clone the repository
git clone https://github.com/astroufsc/chimera-schneiderotb.git
cd chimera-schneiderotb

# Install dependencies
uv sync

# Install pre-commit hooks
uv run pre-commit install --install-hooks
```

### Running Tests

```bash
uv run pytest
```

### Code Quality

This project uses:
- [Ruff](https://docs.astral.sh/ruff/) for linting and formatting
- [pre-commit](https://pre-commit.com/) for automated checks

```bash
# Run linter
uv run ruff check

# Run formatter
uv run ruff format

# Run all pre-commit hooks
uv run pre-commit run --all-files
```

## License

GPL-2.0-or-later

## Contact

For more information, contact us on chimera's discussion list:
https://groups.google.com/forum/#!forum/chimera-discuss

Bug reports and patches are welcome and can be sent over our GitHub page:
https://github.com/astroufsc/chimera-schneiderotb
