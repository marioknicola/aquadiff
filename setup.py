from setuptools import setup

## AQUADIFF: in-house fork of MR-BIAS (https://github.com/JamesCKorte/mrbias); the Python
## package keeps the name "mrbias" so upstream code and imports still work.

setup(
   name='aquadiff',
   version='0.3.0',
   description='AQUADIFF (Automated Quality Assurance for Diffusion): diffusion MRI QA with the CaliberMRI diffusion phantom, built on MR-BIAS by James Korte et al.',
   license_files = ('LICENSE',),
   author='MR-BIAS: James Korte et al.; AQUADIFF fork: GSTT MR Physics',
   url='https://github.com/marioknicola/aquadiff',
   packages=['mrbias'],  #same as name
   package_data={"mrbias": ["roi_reference_values/caliber_system_phantom/*.csv",
                            "roi_reference_values/caliber_system_phantom/batch1_sn_lte_130-0041/*.csv",
                            "roi_reference_values/caliber_system_phantom/batch2_sn_gte_130-0042/*.csv",
                            "roi_reference_values/caliber_system_phantom/batch2p5_sn_gte_130-0133/*.csv",
                            "roi_reference_values/diffusion_phantom/*.csv",
                            "roi_reference_values/diffusion_phantom/*/*.csv",
                            "roi_detection_templates/siemens_skyra_3p0T/dicom/*",
                            "roi_detection_templates/siemens_skyra_3p0T/*.yaml"]},
   install_requires=['Pillow', 'lmfit', 'SimpleITK>=2.0', 'numpy', 'pandas<3.0', 'scipy', 'pyyaml', 'pydicom', 'matplotlib', 'seaborn', 'reportlab', 'scikit-image', 'pypdf', 'openpyxl'], #external packages as dependencies
)
