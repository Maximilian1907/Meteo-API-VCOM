from setuptools import setup, find_packages  

setup(  
    name="meteocontrol_api",                
    version="0.1.0",                      
    packages=find_packages(),           
    install_requires=[                    
        "requests",  
        "python-dotenv",  
        "pandas",  
    ],  
    author="Maximilian Lentner",          
    description="Python-Bibliothek für Meteocontrol API-Zugriff",  
    classifiers=[                           
        "Programming Language :: Python :: 3",  
        "License :: OSI Approved :: MIT License",  
        "Operating System :: OS Independent",  
    ],  
    python_requires=">=3.10",              
)