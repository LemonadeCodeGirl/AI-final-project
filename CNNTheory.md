# The following below is theory on how neural networks are structed 

# INPUT LAYER
    
    The input layer is determined by the format of our data. Each node in the input layer represents a discrete feature of our input.
    For example a 28 x 28 pixel image --> 784 x 3 channels (AKA RGB). So an effective input layer for this example would consist of 2352 input nodes. The key thing to consider is feature representation and the proper capturing of it.

    An important thing to consider is the overall size of our input layer and standardize around that. For example if we select an image standard of 224 x 224 pixels we are going to have to resizes images to meet this requirement whether they larger or smaller. 
    
    So the question is more input nodes the better the performance ?...
        
        It depends. With more inputs you can  capture more information but as the dimensions increase the data becomes sparse; the data points become fatther apart in higher dimensions. The reason why this matters is because machine learning works by finding patterns in NEARBY neighbors. In high dimensions the points have no close neighbors.

    But you just have one image, so why not just one input ?...

        Simply put, you'd lose all the information. Imagine trying to summarize an entire book with just one word; you'd be missing important content/context. A convolutioal network looks at small neigborhoods of pixles; in doing this it learns to recognize things based on repeating patterns.

# HIDDEN LAYER 

    The hidden layer density/width refers to the number of nodes/neurons in each respective hidden layer. Wider layers can represent more complex functions and feature combinations. Theoretically, a single hidden layer with enough neurons can approximate any function [Assuming there are infinite nodes/neurons].

    So how wide should a layer be ?...

        If TOO NARROW: you risk the possibility of underfitting the data and the network does not learn underlying patterns as well [fails to capture complexity].

        If TOO WIDE: you risk the possibility of overfitting the data and the network "memorizes" instead of learning to spot patterns
    
    So it better to go with more hidden layers then ?

        In practice yes, this is the approach that is typically adopted withing industry. Additionally each layer can learn compositional representations (for the sake of pictures it could be edges -> textures -> objects). We as humans understand features in hierarchical manner.
    
    Is there a methodolgy to providing dimentions to hidden layers ?...

        Yes and no. In industy to goes from powers of 2 gradually decreasing (512, 256, 128, etc) or consistent with (128, 128, 128). So in short there is no exact science to determining these dimentions, it really is pure trial and error based off of intuitions. 
        
        One method is to pick a starting architecture (maybe based on a similar problem or paper)
        Train and evaluate on validation data
       
        Adjust based on results:

        Underfitting? → Add more nodes or layers
        Overfitting? → Reduce nodes/layers or add regularization
        Repeat until performance is good
  

# OUTPUT LAYER

    The output layer is determined by our objective; not arbitrary. We need one output node for every thing we want to identify. Thus we need constrain our problem.
    For example, autonomous vehicles do not classify everypossible object, maybe they do vehicles, signs, lane markings, people, etc. 

    So the question is not "how many objects exist" but rather "what objects MUST I recognize for my application"